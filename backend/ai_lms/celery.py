"""Celery application for AI LMS — event-driven processing.

In development the broker defaults to Redis when available, otherwise tasks run
eagerly (synchronously) so the outbox → broker → subscriber pipeline works
without external services. Production overrides via env vars:
  CELERY_BROKER_URL, CELERY_RESULT_BACKEND, CELERY_TASK_ALWAYS_EAGER
"""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ai_lms.settings")

app = Celery("ai_lms")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f"Request: {self.request!r}")
