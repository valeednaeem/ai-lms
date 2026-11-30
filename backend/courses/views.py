from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from users.permissions import IsTeacherOrAdminOrReadOnly

from .models import Category, Course, Lesson, Module
from .serializers import CategorySerializer, CourseSerializer, LessonSerializer, ModuleSerializer


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.select_related("category").all()
    serializer_class = CourseSerializer
    permission_classes = [IsTeacherOrAdminOrReadOnly]

    def perform_create(self, serializer):
        from django.utils.text import slugify

        user = self.request.user
        teacher = user if (user.is_authenticated and (user.is_superuser or user.is_staff or getattr(user, "is_teacher", False))) else None
        # Auto-generate a unique slug from the title when not supplied.
        slug = serializer.validated_data.get("slug") or slugify(serializer.validated_data.get("title", ""))
        base = slug or "course"
        slug = base
        n = 1
        while Course.objects.filter(slug=slug).exists():
            n += 1
            slug = f"{base}-{n}"
        serializer.save(teacher=teacher, slug=slug)

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not (user.is_authenticated and (user.is_superuser or user.is_staff)):
            qs = qs.filter(status="published")
        status_param = self.request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param)
        slug = self.request.query_params.get("slug")
        if slug:
            qs = qs.filter(slug=slug)
        return qs

    def retrieve(self, request, *args, **kwargs):
        course = self.get_object()
        # Personalization signal: record the view (history + outbox).
        if request.user.is_authenticated:
            from events.models import LearningEvent, OutboxEvent

            event = LearningEvent.objects.create(
                user=request.user,
                event_type="course_viewed",
                entity_type="course",
                entity_id=str(course.id),
                payload={"course_id": course.id},
                idempotency_key=f"course_viewed:{request.user.id}:{course.id}:{timezone.now().strftime('%Y%m%d%H')}",
            )
            OutboxEvent.objects.create(event=event, payload={})
        return Response(self.get_serializer(course).data)

    @action(detail=False, methods=["get"], url_path="featured")
    def featured(self, request):
        featured = Course.objects.filter(status="published").order_by("-id")[:6]
        return Response(CourseSerializer(featured, many=True, context={"request": request}).data)


class ModuleViewSet(viewsets.ModelViewSet):
    queryset = Module.objects.select_related("course").all()
    serializer_class = ModuleSerializer
    permission_classes = [AllowAny]


class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.select_related("module__course").all()
    serializer_class = LessonSerializer
    permission_classes = [AllowAny]
