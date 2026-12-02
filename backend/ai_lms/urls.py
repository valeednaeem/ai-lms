from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from rest_framework import routers

from assessments.views import AssessmentAttemptViewSet, AssessmentViewSet, QuestionViewSet
from courses.views import CategoryViewSet, CourseViewSet, LessonViewSet, ModuleViewSet
from enrollments.views import CertificateViewSet, EnrollmentViewSet, LessonProgressViewSet
from events.views import BrokerSubscriptionViewSet, LearningEventViewSet, OutboxEventViewSet
from notifications.views import NotificationViewSet
from recommendations.views import RecommendationFeedbackViewSet, RecommendationViewSet
from users.views import AuthViewSet, LearningProfileViewSet, UserViewSet

router = routers.DefaultRouter()
router.register(r"users", UserViewSet, basename="user")
router.register(r"auth", AuthViewSet, basename="auth")
router.register(r"profiles", LearningProfileViewSet, basename="profile")
router.register(r"categories", CategoryViewSet, basename="category")
router.register(r"courses", CourseViewSet, basename="course")
router.register(r"modules", ModuleViewSet, basename="module")
router.register(r"lessons", LessonViewSet, basename="lesson")
router.register(r"enrollments", EnrollmentViewSet, basename="enrollment")
router.register(r"lesson-progress", LessonProgressViewSet, basename="lessonprogress")
router.register(r"certificates", CertificateViewSet, basename="certificate")
router.register(r"assessments", AssessmentViewSet, basename="assessment")
router.register(r"questions", QuestionViewSet, basename="question")
router.register(r"attempts", AssessmentAttemptViewSet, basename="attempt")
router.register(r"events", LearningEventViewSet, basename="learningevent")
router.register(r"outbox-events", OutboxEventViewSet, basename="outboxevent")
router.register(r"broker-subscriptions", BrokerSubscriptionViewSet, basename="brokersubscription")
router.register(r"recommendations", RecommendationViewSet, basename="recommendation")
router.register(r"recommendation-feedback", RecommendationFeedbackViewSet, basename="recommendationfeedback")
router.register(r"notifications", NotificationViewSet, basename="notification")

def health(request):
    """Health check for Render. 200 + DB ping; no secrets."""
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        db_ok = False
    return JsonResponse({"status": "ok" if db_ok else "degraded", "database": db_ok})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/health/", health, name="health"),
    path("healthz", health, name="healthz"),
]
