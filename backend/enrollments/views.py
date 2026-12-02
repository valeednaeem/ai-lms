from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from courses.models import Course
from .models import Certificate, Enrollment, LessonProgress
from .serializers import CertificateSerializer, EnrollmentSerializer, LessonProgressSerializer
from .services import complete_lesson


def _unmet_prerequisites(user, course):
    """Return list of unmet prerequisite slugs (server-verified completion).

    Course.prerequisites = list of prerequisite course slugs. A prerequisite
    is satisfied only if `user` has a COMPLETED enrollment in that course.
    Self-references are ignored; circular dependencies simply can't be satisfied
    (reported as unmet)."""
    prereqs = list(course.prerequisites or [])
    if not prereqs:
        return []
    unmet = []
    for slug in prereqs:
        if slug == course.slug:
            continue
        ok = Enrollment.objects.filter(
            user=user, course__slug=slug, status="completed"
        ).exists()
        if not ok:
            unmet.append(slug)
    return unmet


class EnrollmentViewSet(viewsets.ModelViewSet):
    queryset = Enrollment.objects.select_related("user", "course").all()
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, status="active")

    def create(self, request, *args, **kwargs):
        return Response(
            {"detail": "Use POST /api/enrollments/course/<id>/ to enroll."}, status=405
        )

    # --- Protected enrollment integrity (B) -------------------------------
    def _staff_only(self, request):
        return bool(request.user and request.user.is_authenticated and
                    (request.user.is_superuser or request.user.is_staff))

    def update(self, request, *args, **kwargs):
        if not self._staff_only(request):
            return Response({"detail": "Enrollment records cannot be modified by students."}, status=403)
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        if not self._staff_only(request):
            return Response({"detail": "Enrollment records cannot be modified by students."}, status=403)
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        # No hard-deleting enrollments; students cannot remove records.
        if not self._staff_only(request):
            return Response({"detail": "Enrollment records cannot be deleted by students."}, status=403)
        return Response({"detail": "Enrollment deletion restricted; use a controlled withdrawal."}, status=405)

    @action(detail=False, methods=["post"], url_path=r"course/(?P<course_id>\d+)")
    def enroll(self, request, course_id):
        course = get_object_or_404(Course, pk=course_id, status="published")
        if course.access == "private":
            return Response({"detail": "This course is not open for enrollment."}, status=403)
        if course.access == "paid":
            # No approved payment provider; verified payment required. NOT invented.
            from courses.access import has_verified_payment

            if not has_verified_payment(request.user, course):
                return Response(
                    {"detail": "This paid course requires verified payment before enrollment."},
                    status=403,
                )

        # Prerequisite enforcement (server-side; not trusting frontend progress).
        unmet = _unmet_prerequisites(request.user, course)
        if unmet:
            return Response(
                {
                    "detail": "Prerequisites not satisfied.",
                    "unmet_prerequisites": unmet,
                },
                status=403,
            )

        try:
            with transaction.atomic():
                # Idempotent + race-safe: unique_together(user, course) backs this up.
                enrollment, created = Enrollment.objects.get_or_create(
                    user=request.user, course=course, defaults={"status": "active"}
                )
                if created:
                    for module in course.modules.all():
                        for lesson in module.lessons.filter(is_published=True):
                            LessonProgress.objects.get_or_create(
                                enrollment=enrollment, lesson=lesson, defaults={"status": "not_started"}
                            )

                    # Personalization signal: course enrolled → history + outbox.
                    from events.models import LearningEvent, OutboxEvent

                    event = LearningEvent.objects.create(
                        user=request.user,
                        event_type="course_enrolled",
                        entity_type="course",
                        entity_id=str(course.id),
                        payload={"course_id": course.id, "enrollment_id": enrollment.id},
                        idempotency_key=f"course_enrolled:{enrollment.id}",
                    )
                    OutboxEvent.objects.create(event=event, payload={})
        except IntegrityError:
            # Concurrent insert lost the race against unique_together; re-fetch.
            enrollment = Enrollment.objects.get(user=request.user, course=course)

        return Response({"enrollment": EnrollmentSerializer(enrollment).data})


class LessonProgressViewSet(viewsets.ModelViewSet):
    queryset = LessonProgress.objects.select_related("enrollment__user", "enrollment__course", "lesson").all()
    permission_classes = [IsAuthenticated]
    serializer_class = LessonProgressSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(enrollment__user=self.request.user)

    # No direct creation/deletion/forging of progress; only start/complete
    # via the business-logic endpoints below.
    def create(self, request, *args, **kwargs):
        return Response({"detail": "Progress is created by enrollment."}, status=405)

    def destroy(self, request, *args, **kwargs):
        return Response({"detail": "Progress records cannot be deleted."}, status=405)

    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.partial_update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        return self._apply(instance, request, force_status=(request.data.get("status") or "").strip() or None)

    def _apply(self, instance, request, force_status=None):
        # Read intent; do NOT raw-save `status`. Completion only via complete_lesson.
        requested_status = force_status if force_status is not None else (request.data.get("status") or "").strip()

        from courses.access import can_access_lesson

        if not can_access_lesson(request.user, instance.lesson):
            return Response({"detail": "Not found."}, status=404)

        if instance.enrollment.user_id != request.user.id and not request.user.is_staff:
            return Response({"detail": "Not found."}, status=404)

        if requested_status == "completed":
            if instance.status != "completed":
                complete_lesson(instance.enrollment, instance.lesson)
            instance.refresh_from_db()
        elif requested_status == "in_progress":
            if instance.status != "completed":
                instance.status = "in_progress"
                from django.utils import timezone as _tz

                instance.started_at = instance.started_at or _tz.now()
                instance.last_accessed_at = _tz.now()
                instance.save(update_fields=["status", "started_at", "last_accessed_at"])
                self._lesson_started(instance)
        return Response(LessonProgressSerializer(instance).data)

    def _lesson_started(self, instance):
        from events.models import LearningEvent  # local import avoids app-load cycles

        LearningEvent.objects.create(
            user=instance.enrollment.user,
            event_type="lesson_started",
            entity_type="lesson",
            entity_id=str(instance.lesson_id),
            payload={"lesson_id": instance.lesson_id, "course_id": instance.enrollment.course_id},
            idempotency_key=f"lesson_started:{instance.enrollment_id}:{instance.lesson_id}",
        )

    @action(detail=True, methods=["post"], url_path="start")
    def start(self, request, pk=None):
        instance = self.get_object()
        return self._apply(instance, request, force_status="in_progress")

    @action(detail=True, methods=["post"], url_path="complete")
    def complete(self, request, pk=None):
        instance = self.get_object()
        return self._apply(instance, request, force_status="completed")


class CertificateViewSet(viewsets.ModelViewSet):
    queryset = Certificate.objects.select_related("user", "course", "enrollment").all()
    serializer_class = CertificateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)

    # Certificates are issued only by the server on verified course completion;
    # not created/modified/deleted via API.
    def create(self, request, *args, **kwargs):
        return Response({"detail": "Certificates are issued automatically."}, status=405)

    def update(self, request, *args, **kwargs):
        return Response({"detail": "Certificates cannot be modified."}, status=405)

    def partial_update(self, request, *args, **kwargs):
        return Response({"detail": "Certificates cannot be modified."}, status=405)

    def destroy(self, request, *args, **kwargs):
        return Response({"detail": "Certificates cannot be deleted."}, status=405)
