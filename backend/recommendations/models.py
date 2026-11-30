from django.conf import settings
from django.db import models


class Recommendation(models.Model):
    SOURCE_CHOICES = [
        ("rule", "Rule-Based"),
        ("content", "Content-Based"),
        ("collaborative", "Collaborative"),
        ("ai", "AI Generated"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommendations")
    course = models.ForeignKey("courses.Course", on_delete=models.CASCADE, related_name="recommendations")
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="rule")
    reason = models.JSONField(default=dict, help_text="Explainable recommendation payload, e.g. matched interests.")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("user", "course")


class RecommendationFeedback(models.Model):
    ACTION_CHOICES = [
        ("dismissed", "Dismissed"),
        ("clicked", "Clicked"),
        ("rated", "Rated"),
    ]

    recommendation = models.ForeignKey(Recommendation, on_delete=models.CASCADE, related_name="feedback")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommendation_feedback")
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, default="dismissed")
    rating = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
