from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from users.models import LearningProfile

User = get_user_model()

DEFAULT_PASSWORD = "Nightshift2026!"

USERS = [
    {
        "email": "student@nightshift.academy",
        "is_staff": False,
        "is_superuser": False,
        "is_teacher": False,
        "learning": {"preferred_difficulty": "Beginner", "interests": ["Artificial Intelligence", "Generative AI"]},
    },
    {
        "email": "teacher@nightshift.academy",
        "is_staff": False,
        "is_superuser": False,
        "is_teacher": True,
        "learning": {"preferred_difficulty": "Advanced"},
    },
    {
        "email": "admin@nightshift.academy",
        "is_staff": True,
        "is_superuser": True,
        "is_teacher": False,
        "learning": {"preferred_difficulty": "All"},
    },
]


class Command(BaseCommand):
    help = "Create seeded accounts for each user type (student / teacher / admin)."

    def add_arguments(self, parser):
        parser.add_argument("--password", default=DEFAULT_PASSWORD)

    def handle(self, *args, **options):
        password = options["password"]
        for spec in USERS:
            user, created = User.objects.get_or_create(
                email=spec["email"],
                defaults={
                    "is_staff": spec["is_staff"],
                    "is_superuser": spec["is_superuser"],
                    "is_teacher": spec["is_teacher"],
                    "is_active": True,
                },
            )
            # Idempotent: reset password + role flags on re-run.
            user.is_staff = spec["is_staff"]
            user.is_superuser = spec["is_superuser"]
            user.is_teacher = spec["is_teacher"]
            user.is_active = True
            user.set_password(password)
            user.save()

            profile, _ = LearningProfile.objects.get_or_create(user=user)
            for key, value in spec.get("learning", {}).items():
                setattr(profile, key, value)
            profile.save()

            verb = "Created" if created else "Updated"
            role = (
                "admin"
                if spec["is_superuser"]
                else "teacher"
                if spec["is_teacher"]
                else "staff"
                if spec["is_staff"]
                else "student"
            )
            self.stdout.write(self.style.SUCCESS(f"{verb} {role}: {spec['email']}"))

        # Assign teacher-authored courses to the seeded teacher account.
        from courses.models import Course

        teacher = User.objects.filter(email="teacher@nightshift.academy").first()
        if teacher:
            count = Course.objects.filter(teacher__isnull=True).update(teacher=teacher)
            self.stdout.write(self.style.SUCCESS(f"Assigned {count} unowned course(s) to teacher."))

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Seed users ready. Password: " + password))
