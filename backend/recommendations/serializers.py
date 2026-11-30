from rest_framework import serializers

from .models import Recommendation, RecommendationFeedback


class RecommendationSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    course_slug = serializers.CharField(source="course.slug", read_only=True)
    course_description = serializers.CharField(source="course.description", read_only=True)
    course_difficulty = serializers.CharField(source="course.difficulty", read_only=True)
    course_access = serializers.CharField(source="course.access", read_only=True)
    course_category = serializers.CharField(source="course.category.name", read_only=True)
    course_thumbnail = serializers.CharField(source="course.thumbnail", read_only=True)

    class Meta:
        model = Recommendation
        fields = (
            "id",
            "user",
            "course",
            "course_title",
            "course_slug",
            "course_description",
            "course_difficulty",
            "course_access",
            "course_category",
            "course_thumbnail",
            "source",
            "reason",
            "created_at",
        )
        read_only_fields = ("id", "user", "created_at")


class RecommendationFeedbackSerializer(serializers.ModelSerializer):
    recommendation_detail = RecommendationSerializer(source="recommendation", read_only=True)

    class Meta:
        model = RecommendationFeedback
        fields = ("id", "recommendation", "recommendation_detail", "user", "action", "rating", "created_at")
