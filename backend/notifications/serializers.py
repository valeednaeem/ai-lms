from rest_framework import serializers

from .models import AppNotification


class AppNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = AppNotification
        fields = ("id", "user", "type", "title", "body", "payload", "read", "created_at")
