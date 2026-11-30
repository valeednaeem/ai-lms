from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from courses.models import Course
from .models import Certificate, Enrollment, LessonProgress
from .serializers import CertificateSerializer, EnrollmentSerializer, LessonProgressSerializer
from .services import complete_lesson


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

    @action(detail=False, methods=["post"], url_path=r"course/(?P<course_id>\d+)")
    def enroll(self, request, course_id):
        course = get_object_or_404(Course, pk=course_id, status="published")
        if course.access == "private":
            return Response({"detail": "This course is not open for enrollment."}, status=403)
        enrollment, created = Enrollment.objects.get_or_create(
            user=request.user, course=course, defaults={"status": "active"}
        )
        if created:
            for module in course.modules.all():
                for lesson in module.lessons.filter(is_published=True):
                    LessonProgress.objects.create(enrollment=enrollment, lesson=lesson, status="not_started")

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

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if serializer.validated_data.get("status") == "completed":
            complete_lesson(instance.enrollment, instance.lesson)
        elif serializer.validated_data.get("status") == "in_progress":
            from events.models import LearningEvent  # local import avoids app-load cycles

            LearningEvent.objects.create(
                user=instance.enrollment.user,
                event_type="lesson_started",
                entity_type="lesson",
                entity_id=str(instance.lesson_id),
                payload={"lesson_id": instance.lesson_id, "course_id": instance.enrollment.course_id},
                idempotency_key=f"lesson_started:{instance.enrollment_id}:{instance.lesson_id}",
            )

        return Response(serializer.data)


class CertificateViewSet(viewsets.ModelViewSet):
    queryset = Certificate.objects.select_related("user", "course", "enrollment").all()
    serializer_class = CertificateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)
