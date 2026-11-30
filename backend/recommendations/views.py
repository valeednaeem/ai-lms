from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .engine import generate_recommendations_for_user
from .models import Recommendation, RecommendationFeedback
from .serializers import RecommendationFeedbackSerializer, RecommendationSerializer


class RecommendationViewSet(viewsets.ModelViewSet):
    queryset = Recommendation.objects.select_related("user", "course").all()
    serializer_class = RecommendationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request):
        """Regenerate the learner's recommendations on demand (also used by the
        event pipeline / Celery worker in production)."""
        generated = generate_recommendations_for_user(request.user, limit=10)
        qs = self.get_queryset()
        return Response({
            "generated": len(generated),
            "count": qs.count(),
            "results": RecommendationSerializer(qs[:10], many=True).data,
        })


class RecommendationFeedbackViewSet(viewsets.ModelViewSet):
    queryset = RecommendationFeedback.objects.select_related("user", "recommendation").all()
    serializer_class = RecommendationFeedbackSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)
