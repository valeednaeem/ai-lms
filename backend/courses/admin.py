from django.contrib import admin
from django.urls import reverse

from .models import Category, Course, Lesson, Module


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "status")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "slug")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "teacher", "difficulty", "access", "status", "created_at")
    list_filter = ("status", "access", "difficulty", "category")
    search_fields = ("title", "slug", "description")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ("course", "title", "order")
    list_filter = ("course",)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("module", "title", "type", "order", "duration_minutes", "is_published")
    list_filter = ("type", "module", "is_published")
    search_fields = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}
