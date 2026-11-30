"""Event processing pipeline: outbox → broker → subscribers.

The transactional outbox guarantees durable capture. A Celery task (or the
management command `process_events` in dev) drains pending outbox records and
fans out to subscribers: learning history, recommendations, and notifications.
"""
from django.utils import timezone


def process_outbox_event(outbox) -> bool:
    """Process a single OutboxEvent through its subscriber pipeline.

    Returns True on success. Idempotent: re-processing a processed event is a
    no-op, and event-level idempotency keys already prevent duplicates.
    """
    from notifications.models import AppNotification
    from recommendations.engine import generate_recommendations_for_user

    if outbox.status == "processed":
        return True

    outbox.status = "processing"
    outbox.attempts += 1
    outbox.save(update_fields=["status", "attempts"])

    event = outbox.event
    user = event.user

    try:
        # Subscriber 1: learning history — nothing to do beyond the
        # append-only LearningEvent row (already written transactionally).
        # Here we could derive "current progress" views / aggregates.

        # Subscriber 2: recommendations — refresh on meaningful progress.
        if event.event_type in ("lesson_completed", "course_enrolled", "course_completed", "profile_updated"):
            if user is not None:
                generate_recommendations_for_user(user, limit=10)

        # Subscriber 3: notifications — surface key milestones to the learner.
        if user is not None and event.event_type in ("course_completed", "lesson_completed"):
            AppNotification.objects.create(
                user=user,
                type="progress",
                title="Learning progress",
                body=f"Nice work — lesson {event.payload.get('lesson_id', event.entity_id)} marked complete.",
                payload=event.payload,
            )

        outbox.status = "processed"
        outbox.processed_at = timezone.now()
        outbox.save(update_fields=["status", "processed_at"])
        return True

    except Exception:
        outbox.status = "failed"
        outbox.save(update_fields=["status"])
        raise


def drain_outbox(limit: int = 100) -> dict:
    """Drain pending outbox events in order. Returns a summary."""
    from .models import OutboxEvent

    processed = failed = 0
    pending = OutboxEvent.objects.filter(status="pending").order_by("id")[:limit]
    for outbox in pending:
        try:
            if process_outbox_event(outbox):
                processed += 1
        except Exception:
            failed += 1

    return {"processed": processed, "failed": failed}
