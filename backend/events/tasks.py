"""Celery tasks for the event-driven learning pipeline."""
from celery import shared_task

from .services import drain_outbox


@shared_task(name="events.process_outbox")
def process_outbox(limit: int = 100):
    """Drain pending outbox events → broker subscribers."""
    return drain_outbox(limit=limit)


@shared_task(name="events.regenerate_recommendations")
def regenerate_recommendations(user_id: int):
    """Refresh a user's recommendations (used by event pipeline)."""
    from django.contrib.auth import get_user_model

    from recommendations.engine import generate_recommendations_for_user

    User = get_user_model()
    user = User.objects.filter(id=user_id).first()
    if user is None:
        return {"generated": 0}
    generated = generate_recommendations_for_user(user, limit=10)
    return {"generated": len(generated)}
