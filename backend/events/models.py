from django.conf import settings
from django.db import models


class LearningEvent(models.Model):
    """Append-only learning history. Source of truth for personalization signals."""

    EVENT_TYPES = [
        ("user_registered", "User Registered"),
        ("profile_updated", "Profile Updated"),
        ("course_viewed", "Course Viewed"),
        ("course_searched", "Course Searched"),
        ("category_explored", "Category Explored"),
        ("course_enrolled", "Course Enrolled"),
        ("course_started", "Course Started"),
        ("lesson_started", "Lesson Started"),
        ("lesson_completed", "Lesson Completed"),
        ("course_completed", "Course Completed"),
        ("quiz_attempted", "Quiz Attempted"),
        ("assessment_completed", "Assessment Completed"),
        ("course_bookmarked", "Course Bookmarked"),
        ("course_rated", "Course Rated"),
        ("recommendation_clicked", "Recommendation Clicked"),
        ("recommendation_dismissed", "Recommendation Dismissed"),
        ("lesson_bookmarked", "Lesson Bookmarked"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="learning_events")
    event_type = models.CharField(max_length=60, choices=EVENT_TYPES)
    entity_type = models.CharField(max_length=60, blank=True, help_text="e.g. course, lesson, assessment.")
    entity_id = models.CharField(max_length=60, blank=True, null=True)
    payload = models.JSONField(default=dict, blank=True)
    idempotency_key = models.CharField(max_length=255, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "created_at"]), models.Index(fields=["event_type", "created_at"])]


class OutboxEvent(models.Model):
    """Transactional outbox so critical events survive broker failures."""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("processed", "Processed"),
        ("failed", "Failed"),
    ]

    event = models.OneToOneField(LearningEvent, on_delete=models.CASCADE, related_name="outbox_record")
    payload = models.JSONField(default=dict)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    attempts = models.PositiveIntegerField(default=0)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]


class BrokerSubscription(models.Model):
    """Optional manual routing/interest subscriptions (future use)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="broker_subscriptions")
    topic = models.CharField(max_length=80)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("user", "topic")
