from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from rest_framework.test import APIClient

from courses.models import Category, Course
from events.models import LearningEvent, OutboxEvent
from .models import Enrollment, LessonProgress

User = get_user_model()


def make_course(**kw):
    cat, _ = Category.objects.get_or_create(name="Artificial Intelligence", defaults={"slug": "artificial-intelligence"})
    defaults = dict(
        title="Intro to AI",
        slug="intro-to-ai",
        category=cat,
        description="x",
        difficulty="Beginner",
        access="free",
        status="published",
    )
    defaults.update(kw)
    return Course.objects.create(**defaults)


class EnrollmentTestBase(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(email="student@example.com", password="SuperSecret123!")
        self.other = User.objects.create_user(email="other@example.com", password="SuperSecret123!")
        self.course = make_course()

    def client_for(self, user, enforce_csrf=False):
        c = APIClient(enforce_csrf_checks=enforce_csrf)
        c.force_authenticate(user)
        return c


class SuccessfulEnrollmentTests(EnrollmentTestBase):
    def test_valid_student_enrolls_in_available_free_course(self):
        c = self.client_for(self.student)
        resp = c.post(f"/api/enrollments/course/{self.course.id}/")
        self.assertEqual(resp.status_code, 200, resp.content)
        enr = Enrollment.objects.get(user=self.student, course=self.course)
        self.assertEqual(enr.status, "active")
        self.assertEqual(enr.user, self.student)  # authenticated identity, not browser-supplied
        # response shape
        body = resp.json()["enrollment"]
        self.assertEqual(body["course"], self.course.id)
        self.assertEqual(body["user"], self.student.id)

    def test_enrollment_persisted_and_appears_in_my_courses(self):
        c = self.client_for(self.student)
        c.post(f"/api/enrollments/course/{self.course.id}/")
        resp = c.get("/api/enrollments/")
        self.assertEqual(resp.status_code, 200)
        results = resp.json()["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["course"], self.course.id)

    def test_course_access_granted(self):
        c = self.client_for(self.student)
        c.post(f"/api/enrollments/course/{self.course.id}/")
        # enrolled student can fetch the course + their progress
        self.assertEqual(c.get(f"/api/courses/{self.course.id}/").status_code, 200)
        prog = c.get("/api/lesson-progress/").json()["results"]
        # no lessons seeded in this minimal course; just confirm endpoint works
        self.assertIsInstance(prog, list)

    def test_course_enrolled_event_and_outbox(self):
        c = self.client_for(self.student)
        c.post(f"/api/enrollments/course/{self.course.id}/")
        ev = LearningEvent.objects.filter(user=self.student, event_type="course_enrolled").count()
        self.assertEqual(ev, 1)
        self.assertEqual(OutboxEvent.objects.filter(event__event_type="course_enrolled").count(), 1)


class AuthenticationAuthorizationTests(EnrollmentTestBase):
    def test_logged_out_user_cannot_enroll(self):
        c = APIClient()
        resp = c.post(f"/api/enrollments/course/{self.course.id}/")
        self.assertIn(resp.status_code, (401, 403))
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_student_cannot_enroll_another_user(self):
        c = self.client_for(self.student)
        resp = c.post(f"/api/enrollments/course/{self.course.id}/", {"user": self.other.id}, format="json")
        self.assertEqual(resp.status_code, 200)
        enr = Enrollment.objects.get(course=self.course)
        self.assertEqual(enr.user, self.student)  # NOT other
        self.assertFalse(Enrollment.objects.filter(user=self.other).exists())

    def test_cannot_inject_user_on_generic_create(self):
        c = self.client_for(self.student)
        resp = c.post("/api/enrollments/", {"course": self.course.id, "user": self.other.id}, format="json")
        self.assertNotEqual(resp.status_code, 201)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_invalid_course_id_rejected(self):
        c = self.client_for(self.student)
        resp = c.post("/api/enrollments/course/999999/")
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_student_cannot_read_others_enrollments(self):
        Enrollment.objects.create(user=self.other, course=self.course)
        c = self.client_for(self.student)
        resp = c.get("/api/enrollments/")
        self.assertEqual(resp.json()["count"], 0)


class DuplicateAndConcurrencyTests(EnrollmentTestBase):
    def test_repeated_clicks_do_not_create_duplicate(self):
        c = self.client_for(self.student)
        c.post(f"/api/enrollments/course/{self.course.id}/")
        c.post(f"/api/enrollments/course/{self.course.id}/")
        c.post(f"/api/enrollments/course/{self.course.id}/")
        self.assertEqual(Enrollment.objects.filter(user=self.student, course=self.course).count(), 1)

    def test_repeated_api_requests_safe(self):
        c = self.client_for(self.student)
        for _ in range(3):
            resp = c.post(f"/api/enrollments/course/{self.course.id}/")
            self.assertEqual(resp.status_code, 200)
        self.assertEqual(Enrollment.objects.count(), 1)
        self.assertEqual(LearningEvent.objects.filter(event_type="course_enrolled").count(), 1)

    def test_unique_together_enforced_at_db(self):
        Enrollment.objects.create(user=self.student, course=self.course)
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Enrollment.objects.create(user=self.student, course=self.course)

    def test_generic_create_disabled(self):
        c = self.client_for(self.student)
        resp = c.post("/api/enrollments/", {"course": self.course.id, "user": self.student.id}, format="json")
        self.assertEqual(resp.status_code, 405)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_status_not_writable_by_student(self):
        c = self.client_for(self.student)
        c.post(f"/api/enrollments/course/{self.course.id}/")
        enr = Enrollment.objects.get(user=self.student, course=self.course)
        resp = c.patch(f"/api/enrollments/{enr.id}/", {"status": "completed"}, format="json")
        # Student cannot modify enrollment at all; protected status read-only.
        self.assertEqual(resp.status_code, 403)
        enr.refresh_from_db()
        self.assertEqual(enr.status, "active")


class CourseEligibilityTests(EnrollmentTestBase):
    def test_unpublished_course_cannot_be_enrolled(self):
        draft = make_course(slug="draft", status="draft")
        c = self.client_for(self.student)
        resp = c.post(f"/api/enrollments/course/{draft.id}/")
        self.assertEqual(resp.status_code, 404)
        self.assertFalse(Enrollment.objects.filter(course=draft).exists())

    def test_private_course_cannot_be_enrolled(self):
        private = make_course(slug="priv", access="private")
        c = self.client_for(self.student)
        resp = c.post(f"/api/enrollments/course/{private.id}/")
        self.assertEqual(resp.status_code, 403)
        self.assertFalse(Enrollment.objects.filter(course=private).exists())


class RegressionAndRoleTests(EnrollmentTestBase):
    def test_student_login_still_works(self):
        c = Client()
        resp = c.post(
            "/api/auth/login/",
            data='{"email": "student@example.com", "password": "SuperSecret123!"}',
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)

    def test_course_browsing_still_works(self):
        c = Client()
        self.assertEqual(c.get("/api/courses/").status_code, 200)
        self.assertEqual(c.get(f"/api/courses/{self.course.id}/").status_code, 200)

    def test_course_details_still_work(self):
        c = self.client_for(self.student)
        resp = c.get(f"/api/courses/{self.course.id}/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("modules", resp.json())

    def test_existing_enrolled_student_retains_access(self):
        Enrollment.objects.create(user=self.student, course=self.course)
        c = self.client_for(self.student)
        self.assertEqual(c.get(f"/api/courses/{self.course.id}/").status_code, 200)
        self.assertEqual(c.get("/api/enrollments/").json()["count"], 1)

    def test_admin_can_list_all_enrollments(self):
        admin = User.objects.create_superuser(email="admin@example.com", password="SuperSecret123!")
        Enrollment.objects.create(user=self.student, course=self.course)
        c = self.client_for(admin)
        resp = c.get("/api/enrollments/")
        self.assertEqual(resp.json()["count"], 1)

    def test_teacher_unaffected(self):
        teacher = User.objects.create_user(email="teacher@example.com", password="SuperSecret123!", is_teacher=True)
        c = self.client_for(teacher)
        # teacher is also an authenticated user; can browse
        self.assertEqual(c.get("/api/courses/").status_code, 200)


@override_settings(CSRF_TRUSTED_ORIGINS=["http://localhost:5173", "http://127.0.0.1:5173", "http://testserver"])
class CsrfEnrollmentTests(TestCase):
    """Real CSRF enforcement (the bug!)."""

    def setUp(self):
        self.student = User.objects.create_user(email="student@example.com", password="SuperSecret123!")
        self.course = make_course()
        self.client = Client(enforce_csrf_checks=True)  # do NOT disable CSRF
        self.client.force_login(self.student)

    def _csrf_token(self):
        self.client.get("/api/auth/csrf/")
        return self.client.cookies.get("csrftoken").value

    def test_csrf_endpoint_sets_cookie_and_returns_token(self):
        resp = self.client.get("/api/auth/csrf/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("csrfToken", resp.json())
        self.assertIn("csrftoken", self.client.cookies)

    def test_enroll_without_csrf_token_rejected_and_not_persisted(self):
        resp = self.client.post(f"/api/enrollments/course/{self.course.id}/")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_enroll_with_csrf_token_succeeds(self):
        token = self._csrf_token()
        resp = self.client.post(
            f"/api/enrollments/course/{self.course.id}/",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(Enrollment.objects.filter(user=self.student, course=self.course).count(), 1)

    def test_enroll_repeated_with_csrf_no_duplicate(self):
        token = self._csrf_token()
        self.client.post(f"/api/enrollments/course/{self.course.id}/", HTTP_X_CSRFTOKEN=token)
        self.client.post(f"/api/enrollments/course/{self.course.id}/", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_csrf_untrusted_origin_rejected(self):
        token = self._csrf_token()
        resp = self.client.post(
            f"/api/enrollments/course/{self.course.id}/",
            HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN="http://evil.example.com",
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(Enrollment.objects.count(), 0)
