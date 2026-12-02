"""Server-side course/lesson content authorization.

Single source of truth for "may this user see protected content?" used by
course detail, lesson list/detail, nested serializers and progress paths.
Frontend route guards are NOT sufficient — every protected endpoint calls this.

Content-access policy (documented in docs/deployment/phase-2-implementation-report.md):

Public (anonymous + authenticated) may see, on PUBLISHED courses only:
  - catalogue metadata (title, slug, category, description, objectives, skills,
    difficulty, access/price, public teacher, public curriculum STRUCTURE:
    module + lesson titles/order/duration/type)
  - explicitly-designated public previews (none currently; reserved)

Protected actual lesson content requires `can_access_content(...)`:
  - free + published course + authenticated active enrollment, OR
  - private course + intended authorization (staff/teacher-assigned/admin; no
    public/self-serve access), OR
  - paid course + VERIFIED payment + active enrollment, OR
  - staff / superuser, OR teacher assigned to this course.

Paid courses: `has_verified_payment` returns False until a real payment
provider + verified payment records exist (none is approved). Paid courses
cannot be enrolled and content is inaccessible. NOT invented.

Unpublished (draft/archived) courses + their lessons: staff/teacher only.
Private courses: no anonymous, no unenrolled student access.
Instructor/admin permissions are preserved.
"""
from django.contrib.auth import get_user_model

ENROLLMENT_ACTIVE_STATUSES = ("active", "completed")


def _is_authenticated(user) -> bool:
    return bool(user and getattr(user, "is_authenticated", False) and getattr(user, "is_active", False))


def is_staff(user) -> bool:
    return _is_authenticated(user) and bool(getattr(user, "is_superuser", False) or getattr(user, "is_staff", False))


def is_teacher_of(user, course) -> bool:
    if not _is_authenticated(user) or course is None:
        return False
    if is_staff(user):
        return True
    if getattr(user, "is_teacher", False) and course.teacher_id == getattr(user, "id", None):
        return True
    return False


def is_privileged(user, course=None) -> bool:
    return is_staff(user) or is_teacher_of(user, course)


def is_enrolled(user, course) -> bool:
    if not _is_authenticated(user) or course is None:
        return False
    from enrollments.models import Enrollment

    return Enrollment.objects.filter(
        user=user, course=course, status__in=ENROLLMENT_ACTIVE_STATUSES
    ).exists()


def has_verified_payment(user, course) -> bool:
    """True only with a verified payment record for (user, course).

    No payment provider / no payment model in this codebase → always False.
    A client-supplied `payment_reference` is NOT trusted. Paid courses stay
    inaccessible until a real payment-verification workflow exists.
    """
    return False


def can_access_content(user, course) -> bool:
    """Whether `user` may read protected lesson content for `course`."""
    if course is None:
        return False

    if is_privileged(user, course):
        return True

    if course.status != "published":
        return False

    if course.access == "private":
        return False  # no self-serve; privileged handled above

    if not _is_authenticated(user):
        return False

    enrolled = is_enrolled(user, course)
    if not enrolled:
        return False

    if course.access == "paid":
        return has_verified_payment(user, course)

    # free + published + authenticated active enrollment
    return True


def can_view_course_metadata(user, course) -> bool:
    """Public catalogue metadata on published courses; privileged always."""
    if course is None:
        return False
    if is_privileged(user, course):
        return True
    return course.status == "published"


def can_access_lesson(user, lesson) -> bool:
    course = lesson.module.course if lesson and lesson.module_id else None
    return can_access_content(user, course)
