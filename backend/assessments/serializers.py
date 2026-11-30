from rest_framework import serializers

from .models import Assessment, AssessmentAttempt, Question


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ("id", "assessment", "prompt", "question_type", "options", "correct_answer", "explanation", "points")

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Never leak answers/explanations to students.
        if not self.context.get("include_answers"):
            data.pop("correct_answer", None)
            data.pop("explanation", None)
        return data


class AssessmentSerializer(serializers.ModelSerializer):
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = Assessment
        fields = (
            "id",
            "course",
            "title",
            "description",
            "assessment_type",
            "instructions",
            "passing_score",
            "is_graded",
            "time_limit_minutes",
            "question_count",
            "created_at",
        )
        read_only_fields = ("id", "course", "question_count", "created_at")

    def get_question_count(self, obj):
        return obj.questions.count()


class AssessmentAttemptSerializer(serializers.ModelSerializer):
    assessment_title = serializers.CharField(source="assessment.title", read_only=True)

    class Meta:
        model = AssessmentAttempt
        fields = (
            "id",
            "user",
            "assessment",
            "assessment_title",
            "status",
            "score",
            "passed",
            "feedback",
            "answers",
            "attempts_count",
            "submitted_at",
            "graded_at",
        )
        read_only_fields = ("id", "user", "status", "score", "passed", "feedback", "attempts_count", "submitted_at", "graded_at")
