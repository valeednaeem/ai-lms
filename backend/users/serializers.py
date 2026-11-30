from rest_framework import serializers

from .models import LearningProfile, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "is_staff", "is_active", "is_superuser", "is_teacher", "date_joined")
        read_only_fields = ("id", "is_staff", "is_active", "is_superuser", "is_teacher", "date_joined")


class LearningProfileSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = LearningProfile
        fields = (
            "id",
            "user",
            "user_email",
            "educational_background",
            "professional_background",
            "skills",
            "interests",
            "preferred_difficulty",
            "preferred_formats",
            "career_interests",
            "learning_goals",
            "preferred_language",
            "updated_at",
        )
        read_only_fields = ("id", "user", "user_email", "updated_at")
