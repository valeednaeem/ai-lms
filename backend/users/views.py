from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import get_user_model
from django.middleware.csrf import get_token
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import LearningProfile
from .serializers import LearningProfileSerializer, UserSerializer

User = get_user_model()


class AuthViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    @action(detail=False, methods=["get"], url_path="csrf")
    def csrf(self, request):
        """Set/return the CSRF token so the SPA can send X-CSRFToken."""
        django_request = getattr(request, "_request", request)
        django_request.csrf_cookie_needs_reset = True
        token = get_token(django_request)
        return Response({"csrfToken": token})

    @action(detail=False, methods=["post"], url_path="login")
    def login(self, request):
        email = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")
        user = authenticate(request, email=email, password=password)
        if user is None:
            return Response({"detail": "Invalid credentials."}, status=400)
        login(request, user)
        return Response(UserSerializer(user).data)

    @action(detail=False, methods=["post"], url_path="logout")
    def logout(self, request):
        logout(request)
        return Response({"detail": "Logged out."})


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("email")
    serializer_class = UserSerializer
    permission_classes = [AllowAny]

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def register(self, request):
        """Self-service registration."""
        email = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")
        if not email or not password:
            return Response({"detail": "Email and password are required."}, status=400)
        if User.objects.filter(email=email).exists():
            return Response({"detail": "A user with this email already exists."}, status=400)
        user = User(email=email)
        user.set_password(password)
        user.is_active = True
        user.save()
        LearningProfile.objects.create(user=user)
        return Response(UserSerializer(user).data, status=201)

    @action(detail=False, methods=["get", "patch"], permission_classes=[IsAuthenticated])
    def me(self, request):
        if request.method == "PATCH":
            profile = request.user.learning_profile
            serializer = LearningProfileSerializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            # Personalization signal: profile updated → refresh recommendations.
            from events.models import LearningEvent, OutboxEvent

            from django.utils import timezone as _tz

            event = LearningEvent.objects.create(
                user=request.user,
                event_type="profile_updated",
                entity_type="profile",
                entity_id=str(profile.id),
                payload={"profile_id": profile.id},
                idempotency_key=f"profile_updated:{profile.id}:{_tz.now().strftime('%Y%m%d%H%M%S%f')}",
            )
            OutboxEvent.objects.create(event=event, payload={})
            from recommendations.engine import generate_recommendations_for_user

            generate_recommendations_for_user(request.user, limit=10)
            return Response(serializer.data)
        user = User.objects.filter(pk=request.user.pk).first()
        profile = getattr(request.user, "learning_profile", None)

        # Dashboard stats for the learner home.
        from enrollments.models import Certificate, Enrollment
        from events.models import LearningEvent
        from notifications.models import AppNotification
        from recommendations.models import Recommendation

        enrollments = Enrollment.objects.filter(user=request.user)
        completed_enrollments = enrollments.filter(status="completed").count()
        active_enrollments = enrollments.filter(status="active").count()
        certificates = Certificate.objects.filter(user=request.user).count()
        recommendations = Recommendation.objects.filter(user=request.user).count()
        unread_notifications = AppNotification.objects.filter(user=request.user, read=False).count()
        recent_events = LearningEvent.objects.filter(user=request.user)[:10]

        return Response(
            {
                "user": UserSerializer(user).data,
                "learning_profile": LearningProfileSerializer(profile).data if profile else None,
                "dashboard": {
                    "enrollments_active": active_enrollments,
                    "enrollments_completed": completed_enrollments,
                    "certificates": certificates,
                    "recommendations": recommendations,
                    "unread_notifications": unread_notifications,
                    "recent_events": [
                        {
                            "event_type": e.event_type,
                            "entity_type": e.entity_type,
                            "entity_id": e.entity_id,
                            "created_at": e.created_at,
                        }
                        for e in recent_events
                    ],
                },
            }
        )


class LearningProfileViewSet(viewsets.ModelViewSet):
    queryset = LearningProfile.objects.select_related("user").all()
    serializer_class = LearningProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)
