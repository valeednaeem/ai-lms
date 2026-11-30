from django.conf import settings
from django.db import models


class AppNotification(models.Model):
    TYPE_CHOICES = [
        ("enrollment", "Enrollment"),
        ("progress", "Progress"),
        ("assessment", "Assessment"),
        ("certificate", "Certificate"),
        ("recommendation", "Recommendation"),
        ("announcement", "Announcement"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    payload = models.JSONField(default=dict, blank=True)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
