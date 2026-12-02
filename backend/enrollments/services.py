from django.conf import settings
from django.utils import timezone

from courses.models import Course
from .models import Certificate, Enrollment, LessonProgress


def course_completion_percentage(enrollment: Enrollment, course: Course) -> float:
    lessons = [l for m in course.modules.all() for l in m.lessons.filter(is_published=True)]
    if not lessons:
        return 0.0
    progress = LessonProgress.objects.filter(enrollment=enrollment, lesson__in=lessons)
    total = len(lessons)
    completed = progress.filter(status="completed").count()
    return round((completed / total) * 100, 2)


def complete_lesson(enrollment: Enrollment, lesson) -> None:
    """Mark a lesson complete, publish the learning event, and evaluate course completion.

    Server-side integrity: only completes a lesson that belongs to this
    enrollment's course; requires content access; idempotent event creation;
    certificate is created ONLY here (not via forged API fields).
    """
    from courses.access import can_access_content

    course = enrollment.course
    # Lesson must belong to this course.
    if lesson.module.course_id != enrollment.course_id:
        raise ValueError("lesson does not belong to enrollment course")
    # Must have access to this course's content.
    if not can_access_content(enrollment.user, course):
        raise PermissionError("not authorized to complete this lesson")

    progress, _created = LessonProgress.objects.get_or_create(
        enrollment=enrollment,
        lesson=lesson,
        defaults={"status": "in_progress"},
    )
    progress.status = "completed"
    progress.completed_at = timezone.now()
    progress.last_accessed_at = timezone.now()
    progress.save()

    from events.models import LearningEvent, OutboxEvent  # local import avoids app-load cycles

    event, event_created = LearningEvent.objects.get_or_create(
        idempotency_key=f"lesson_completed:{enrollment.id}:{lesson.id}",
        defaults={
            "user": enrollment.user,
            "event_type": "lesson_completed",
            "entity_type": "lesson",
            "entity_id": str(lesson.id),
            "payload": {"lesson_id": lesson.id, "course_id": enrollment.course_id, "enrollment_id": enrollment.id},
        },
    )
    if event_created:
        OutboxEvent.objects.create(event=event, payload={})

    # Event-driven personalization hook: refresh recommendations after learning activity.
    from recommendations.engine import generate_recommendations_for_user  # local import

    generate_recommendations_for_user(enrollment.user, limit=10)

    course = enrollment.course
    if course_completion_percentage(enrollment, course) >= 100:
        enrollment.status = "completed"
        enrollment.completed_at = timezone.now()
        enrollment.save(update_fields=["status", "completed_at"])

        from events.models import LearningEvent as _LE, OutboxEvent as _OE

        completed_event, completed_created = _LE.objects.get_or_create(
            idempotency_key=f"course_completed:{enrollment.id}",
            defaults={
                "user": enrollment.user,
                "event_type": "course_completed",
                "entity_type": "course",
                "entity_id": str(course.id),
                "payload": {"course_id": course.id, "enrollment_id": enrollment.id},
            },
        )
        if completed_created:
            _OE.objects.create(event=completed_event, payload={})

        Certificate.objects.get_or_create(
            certificate_id=f"NS-{course.id}-{enrollment.user_id}",
            defaults={
                "user": enrollment.user,
                "course": course,
                "enrollment": enrollment,
                "criteria": {"course_id": course.id, "lessons_completed": True, "source": "auto"},
            },
        )
