from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, Group, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email: str, password: str = "", **extra_fields) -> "User":
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str = "", **extra_fields) -> "User":
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Email-first user account. Roles are managed via Django groups/permissions."""

    email = models.EmailField(unique=True)
    is_staff = models.BooleanField(
        default=False,
        help_text="Designates whether the user can access the admin interface.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text=(
            "Designates whether this user should be considered active. "
            "Unselect this instead of deleting accounts."
        ),
    )
    is_superuser = models.BooleanField(
        default=False,
        help_text="Designates that this user has all permissions without assigning them explicitly.",
    )
    is_teacher = models.BooleanField(
        default=False,
        help_text="Designates whether this user is an instructor who can author courses and review students.",
    )
    date_joined = models.DateTimeField(auto_now_add=True)

    groups = models.ManyToManyField(
        Group,
        related_name="users",
        related_query_name="users",
        help_text="The groups this user belongs to.",
        blank=True,
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        related_name="users",
        related_query_name="users",
        help_text="The permissions this user possesses.",
        blank=True,
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"

    def __str__(self) -> str:
        return self.email


class LearningProfile(models.Model):
    """Evolving, self-reported learner profile + preferences (personalization source)."""

    DIFFICULTY_CHOICES = [
        ("Beginner", "Beginner"),
        ("Intermediate", "Intermediate"),
        ("Advanced", "Advanced"),
        ("All", "All Levels"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learning_profile",
    )
    educational_background = models.CharField(max_length=255, blank=True)
    professional_background = models.CharField(max_length=255, blank=True)
    skills = models.JSONField(default=list, blank=True, help_text="Self-selected skill tags.")
    interests = models.JSONField(default=list, blank=True, help_text="Interest category slugs.")
    preferred_difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="Beginner")
    preferred_formats = models.JSONField(default=list, blank=True, help_text="Preferred lesson types.")
    career_interests = models.JSONField(default=list, blank=True)
    learning_goals = models.JSONField(default=list, blank=True)
    preferred_language = models.CharField(max_length=50, default="en")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"LearningProfile({self.user_id})"
