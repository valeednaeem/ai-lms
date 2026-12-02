from rest_framework import serializers

from .models import Certificate, Enrollment, LessonProgress


class LessonProgressSerializer(serializers.ModelSerializer):
    lesson_title = serializers.CharField(source="lesson.title", read_only=True)
    lesson_type = serializers.CharField(source="lesson.type", read_only=True)

    class Meta:
        model = LessonProgress
        fields = (
            "id", "enrollment", "lesson", "lesson_title", "lesson_type",
            "status", "started_at", "completed_at", "last_accessed_at",
        )
        # Completion is derived server-side via complete_lesson(); students
        # cannot forge status/timestamps through the API.
        read_only_fields = ("id", "enrollment", "lesson", "status", "started_at", "completed_at", "last_accessed_at")


class EnrollmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    course_slug = serializers.CharField(source="course.slug", read_only=True)
    course_description = serializers.CharField(source="course.description", read_only=True)
    course_difficulty = serializers.CharField(source="course.difficulty", read_only=True)

    class Meta:
        model = Enrollment
        fields = (
            "id",
            "user",
            "course",
            "course_title",
            "course_slug",
            "course_description",
            "course_difficulty",
            "status",
            "payment_reference",
            "enrolled_at",
            "completed_at",
        )
        read_only_fields = (
            "id",
            "user",
            "course",
            "status",
            "payment_reference",
            "enrolled_at",
            "completed_at",
        )


class CertificateSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Certificate
        fields = (
            "id",
            "certificate_id",
            "user",
            "user_email",
            "course",
            "course_title",
            "enrollment",
            "criteria",
            "issued_at",
        )
