from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import BrokerSubscription, LearningEvent, OutboxEvent
from .serializers import BrokerSubscriptionSerializer, LearningEventSerializer, OutboxEventSerializer


class LearningEventViewSet(viewsets.ModelViewSet):
    queryset = LearningEvent.objects.select_related("user").all()
    serializer_class = LearningEventSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not (user.is_authenticated and (user.is_superuser or user.is_staff)):
            qs = qs.filter(user=user)
        event_type = self.request.query_params.get("event_type")
        if event_type:
            qs = qs.filter(event_type=event_type)
        entity_type = self.request.query_params.get("entity_type")
        if entity_type:
            qs = qs.filter(entity_type=entity_type)
        return qs

    def create(self, request, *args, **kwargs):
        """Idempotent create: duplicate idempotency keys return the existing event."""
        idempotency_key = request.data.get("idempotency_key")
        if idempotency_key:
            existing = LearningEvent.objects.filter(idempotency_key=idempotency_key).first()
            if existing:
                return Response(LearningEventSerializer(existing).data, status=200)
        try:
            return super().create(request, *args, **kwargs)
        except IntegrityError:
            existing = LearningEvent.objects.filter(idempotency_key=idempotency_key).first()
            if existing:
                return Response(LearningEventSerializer(existing).data, status=200)
            raise


class OutboxEventViewSet(viewsets.ModelViewSet):
    queryset = OutboxEvent.objects.select_related("event").all()
    serializer_class = OutboxEventSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not (user.is_authenticated and (user.is_superuser or user.is_staff)):
            qs = qs.filter(event__user=user)
        return qs

    @action(detail=False, methods=["post"], url_path="drain")
    def drain(self, request):
        """Drain pending outbox events through the subscriber pipeline."""
        from .services import drain_outbox

        summary = drain_outbox(limit=100)
        return Response(summary)


class BrokerSubscriptionViewSet(viewsets.ModelViewSet):
    queryset = BrokerSubscription.objects.select_related("user").all()
    serializer_class = BrokerSubscriptionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)
