from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, default="active", help_text="active | archived")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Course(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("published", "Published"),
        ("archived", "Archived"),
    ]
    ACCESS_CHOICES = [
        ("free", "Free"),
        ("paid", "Paid"),
        ("private", "Private"),
    ]
    DIFFICULTY_CHOICES = [
        ("Beginner", "Beginner"),
        ("Intermediate", "Intermediate"),
        ("Advanced", "Advanced"),
    ]

    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=140, unique=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="courses")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="taught_courses",
    )
    description = models.TextField(blank=True)
    objectives = models.JSONField(default=list, blank=True, help_text="Learning objectives.")
    skills = models.JSONField(default=list, blank=True, help_text="Skills acquired.")
    prerequisites = models.JSONField(default=list, blank=True, help_text="Prerequisite course slugs.")
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="Beginner")
    language = models.CharField(max_length=50, default="en")
    access = models.CharField(max_length=20, choices=ACCESS_CHOICES, default="free")
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    thumbnail = models.ImageField(upload_to="course-thumbnails/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "course"
        verbose_name_plural = "courses"

    def __str__(self) -> str:
        return self.title


class Module(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return f"{self.course.title} · {self.title}"


class Lesson(models.Model):
    TYPE_CHOICES = [
        ("text", "Text"),
        ("video", "Video"),
        ("code", "Code Example"),
        ("interactive", "Interactive Tutorial"),
        ("resource", "Resource"),
        ("quiz", "Quiz"),
        ("assignment", "Assignment"),
        ("project", "Project"),
    ]

    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=140)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="text")
    content = models.JSONField(default=dict, blank=True, help_text="Lesson content payload by type.")
    duration_minutes = models.PositiveIntegerField(default=0)
    order = models.PositiveIntegerField(default=0)
    video_url = models.URLField(blank=True, null=True)
    resources = models.JSONField(default=list, blank=True)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return self.title
