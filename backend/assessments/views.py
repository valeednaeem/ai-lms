from django.utils import timezone
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from courses.models import Course
from .models import Assessment, AssessmentAttempt, Question
from .serializers import AssessmentAttemptSerializer, AssessmentSerializer, QuestionSerializer


class AssessmentViewSet(viewsets.ModelViewSet):
    queryset = Assessment.objects.select_related("course").all()
    serializer_class = AssessmentSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()
        course_id = self.request.query_params.get("course")
        if course_id:
            qs = qs.filter(course_id=course_id)
        return qs


class QuestionViewSet(viewsets.ModelViewSet):
    queryset = Question.objects.select_related("assessment").all()
    serializer_class = QuestionSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()
        assessment_id = self.request.query_params.get("assessment")
        if assessment_id:
            qs = qs.filter(assessment_id=assessment_id)
        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        user = self.request.user
        context["include_answers"] = bool(
            user.is_authenticated and (user.is_superuser or user.is_staff)
        )
        return context


class AssessmentAttemptViewSet(viewsets.ModelViewSet):
    queryset = AssessmentAttempt.objects.select_related("user", "assessment").all()
    permission_classes = [IsAuthenticated]
    serializer_class = AssessmentAttemptSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="start")
    def start(self, request):
        """Start a new attempt for an assessment."""
        assessment = get_object_or_404(Assessment, pk=request.data.get("assessment"))
        last = (
            AssessmentAttempt.objects.filter(user=request.user, assessment=assessment)
            .order_by("-attempts_count")
            .first()
        )
        attempts_count = (last.attempts_count + 1) if last else 1
        attempt = AssessmentAttempt.objects.create(
            user=request.user,
            assessment=assessment,
            status="in_progress",
            attempts_count=attempts_count,
        )
        return Response(AssessmentAttemptSerializer(attempt).data, status=201)

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """Submit answers for grading. Idempotent per attempt (re-submit rejected)."""
        attempt = get_object_or_404(AssessmentAttempt, pk=pk, user=request.user)
        if attempt.status != "in_progress":
            return Response({"detail": "Attempt already submitted."}, status=400)

        answers = request.data.get("answers", [])
        assessment = attempt.assessment
        questions = {q.id: q for q in assessment.questions.all()}

        total_points = sum(q.points for q in questions.values())
        earned = 0.0
        feedback = []
        for answer in answers:
            qid = answer.get("question")
            question = questions.get(qid)
            if question is None:
                continue
            given = answer.get("answer")
            correct = question.correct_answer
            is_correct = (
                given == correct.get("value")
                if isinstance(correct, dict) and "value" in correct
                else given == correct
            )
            if is_correct:
                earned += question.points
            feedback.append({
                "question": qid,
                "correct": is_correct,
                "expected": correct.get("value") if isinstance(correct, dict) else correct,
                "explanation": question.explanation,
            })

        score = round((earned / total_points) * 100, 2) if total_points else 0.0
        attempt.answers = answers
        attempt.score = score
        attempt.passed = score >= assessment.passing_score
        attempt.status = "graded"
        attempt.feedback = {"score": score, "items": feedback}
        attempt.submitted_at = timezone.now()
        attempt.graded_at = timezone.now()
        attempt.save()

        # Publish learning events (history + outbox for the pipeline).
        from events.models import LearningEvent, OutboxEvent

        event = LearningEvent.objects.create(
            user=request.user,
            event_type="assessment_completed",
            entity_type="assessment",
            entity_id=str(assessment.id),
            payload={
                "assessment_id": assessment.id,
                "attempt_id": attempt.id,
                "score": score,
                "passed": attempt.passed,
            },
            idempotency_key=f"assessment_completed:{attempt.id}",
        )
        OutboxEvent.objects.create(event=event, payload={})

        return Response(AssessmentAttemptSerializer(attempt).data)
