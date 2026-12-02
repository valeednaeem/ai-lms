from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from users.permissions import IsTeacherOrAdmin, IsTeacherOrAdminOrReadOnly

from .access import can_access_content, can_access_lesson, can_view_course_metadata, is_privileged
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
        if not is_privileged(user):
            qs = qs.filter(status="published")
        status_param = self.request.query_params.get("status")
        if status_param and is_privileged(user):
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
    permission_classes = [IsTeacherOrAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_privileged(user):
            return qs
        # Public modules only for published, non-private courses; private/unpublished hidden.
        qs = qs.filter(course__status="published").exclude(course__access="private")
        return qs


class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.select_related("module__course").all()
    serializer_class = LessonSerializer
    # Public reads (gated object-level by can_access_content); writes require teacher/admin.
    permission_classes = [IsTeacherOrAdminOrReadOnly]

    def get_queryset(self):
        return super().get_queryset()

    def list(self, request, *args, **kwargs):
        # No global leak: only lessons in courses the user can access (D2).
        user = request.user
        accessible = [l for l in self.get_queryset().filter(is_published=True) if can_access_lesson(user, l)]
        course_id = request.query_params.get("course")
        if course_id:
            accessible = [l for l in accessible if str(l.module.course_id) == str(course_id)]
        page = self.paginate_queryset(accessible)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(accessible, many=True).data)

    def retrieve(self, request, *args, **kwargs):
        lesson = self.get_object()
        if not can_access_lesson(request.user, lesson):
            # 404 to avoid leaking existence; not just hide in frontend.
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(lesson).data)
