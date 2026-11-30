from django.db import models


class Assessment(models.Model):
    TYPE_CHOICES = [
        ("quiz", "Quiz"),
        ("assignment", "Assignment"),
        ("final", "Final Exam"),
    ]

    course = models.ForeignKey("courses.Course", on_delete=models.CASCADE, related_name="assessments")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    assessment_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="quiz")
    instructions = models.TextField(blank=True)
    passing_score = models.FloatField(default=70.0)
    is_graded = models.BooleanField(default=True)
    time_limit_minutes = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class Question(models.Model):
    TYPE_CHOICES = [
        ("mcq", "Multiple Choice"),
        ("mcaq", "Multiple Choice (Multiple Answers)"),
        ("tf", "True / False"),
        ("short", "Short Answer"),
        ("coding", "Coding Exercise"),
    ]

    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="questions")
    prompt = models.TextField()
    question_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="mcq")
    options = models.JSONField(default=list, blank=True, help_text="List of option strings / payloads.")
    correct_answer = models.JSONField(default=dict, blank=True)
    explanation = models.TextField(blank=True)
    points = models.FloatField(default=1.0)

    class Meta:
        ordering = ["id"]


class AssessmentAttempt(models.Model):
    STATUS_CHOICES = [
        ("in_progress", "In Progress"),
        ("submitted", "Submitted"),
        ("graded", "Graded"),
        ("failed", "Failed"),
    ]

    user = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="assessment_attempts")
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="attempts")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_progress")
    score = models.FloatField(null=True, blank=True)
    passed = models.BooleanField(default=False)
    feedback = models.JSONField(default=dict, blank=True)
    answers = models.JSONField(default=list, blank=True)
    attempts_count = models.PositiveIntegerField(default=1)
    submitted_at = models.DateTimeField(null=True, blank=True)
    graded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self) -> str:
        return f"{self.user_id}:{self.assessment_id}:{self.attempts_count}"
