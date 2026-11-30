from rest_framework import serializers

from .models import BrokerSubscription, LearningEvent, OutboxEvent


class LearningEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearningEvent
        fields = (
            "id",
            "user",
            "event_type",
            "entity_type",
            "entity_id",
            "payload",
            "idempotency_key",
            "created_at",
        )
        read_only_fields = ("id", "user", "created_at")


class OutboxEventSerializer(serializers.ModelSerializer):
    event_detail = LearningEventSerializer(source="event", read_only=True)

    class Meta:
        model = OutboxEvent
        fields = ("id", "event", "event_detail", "payload", "status", "attempts", "processed_at", "created_at", "updated_at")


class BrokerSubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrokerSubscription
        fields = ("id", "user", "topic", "is_active", "created_at")
