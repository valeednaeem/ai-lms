from rest_framework import serializers

from .models import Category, Course, Lesson, Module


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description", "status", "created_at")


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = (
            "id",
            "module",
            "title",
            "slug",
            "type",
            "content",
            "duration_minutes",
            "order",
            "video_url",
            "resources",
            "is_published",
        )


class ModuleSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta:
        model = Module
        fields = ("id", "course", "title", "description", "order", "lessons")
        ordering = ["order"]


class CourseSerializer(serializers.ModelSerializer):
    modules = ModuleSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "slug",
            "category",
            "category_name",
            "teacher",
            "description",
            "objectives",
            "skills",
            "prerequisites",
            "difficulty",
            "language",
            "access",
            "price",
            "status",
            "thumbnail",
            "modules",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "teacher", "status", "created_at", "updated_at", "category_name", "modules")
        extra_kwargs = {"slug": {"required": False}, "category": {"required": True}}
