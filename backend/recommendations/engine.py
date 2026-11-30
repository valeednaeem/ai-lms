from courses.models import Course
from .models import Recommendation

DEFAULT_INTEREST_SCORES = {
    "Artificial Intelligence": 5.0,
    "Generative AI": 5.0,
    "Machine Learning": 4.0,
    "Deep Learning": 4.0,
    "Prompt Engineering": 4.0,
    "AI Automation": 3.5,
    "Python Programming": 3.0,
    "Web Development": 2.0,
    "Data Science": 2.5,
    "Cloud Computing": 2.0,
    "Cybersecurity": 2.0,
    "Robotics": 2.0,
    "Emerging Technologies": 3.0,
}


def generate_recommendations_for_user(user, limit: int = 10) -> list:
    """Rule-based recommendation generation with explainable reasons.

    Signals: learner interests from LearningProfile, completed courses, and
    popularity. This is the transparent starting point before content-based /
    collaborative / ML hybrid models.
    """
    from users.models import LearningProfile  # local import to avoid cycles

    profile = getattr(user, "learning_profile", None)
    interests = list(profile.interests) if profile else []
    preferred_difficulty = profile.preferred_difficulty if profile else "Beginner"

    enrolled_course_ids = list(
        user.enrollments.values_list("course_id", flat=True)
    ) if hasattr(user, "enrollments") else []

    candidates = Course.objects.filter(status="published").exclude(
        id__in=enrolled_course_ids
    ).order_by("-id")  # popularity-by-recency stand-in until engagement metrics exist

    recommendations = []
    scored_course_ids = []
    for course in candidates.all()[:50]:
        score = 0.0
        reasons = []
        if course.category.name in interests:
            score += DEFAULT_INTEREST_SCORES.get(course.category.name, 2.0)
            reasons.append(f"Matches your interest in {course.category.name}")
        if course.difficulty == preferred_difficulty or preferred_difficulty == "All":
            score += 1.0
            reasons.append(f"Aligned with your preferred level ({preferred_difficulty})")
        if not reasons:
            reasons.append("Popular in the AI learning community")
            score += 0.5  # baseline so the learner always sees options

        Recommendation.objects.update_or_create(
            user=user,
            course=course,
            defaults={"source": "rule", "reason": {"score": score, "reasons": reasons}},
        )
        recommendations.append({"course": course, "reason": reasons, "score": score})
        scored_course_ids.append(course.id)

    # Drop stale recommendations (enrolled / unpublished courses).
    Recommendation.objects.filter(user=user).exclude(course_id__in=scored_course_ids).delete()

    return recommendations
