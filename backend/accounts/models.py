from typing import ClassVar

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

from accounts.constants import UnitSystem
from accounts.managers import UserManager
from accounts.validators import UsernameValidator
from social.constants import Visibility


class User(AbstractUser):
    """A person with an account, identified by a Username and an Email."""

    username = models.CharField(
        "username",
        max_length=150,
        unique=True,
        help_text="150 characters or fewer. Letters, numbers and . + - _ only.",
        validators=[UsernameValidator()],
        error_messages={"unique": "That Username is already taken."},
    )
    email = models.EmailField("email address")
    # Empty until the User follows the link sent to their Email (FR-AUTH-004).
    email_verified_at = models.DateTimeField("email verified at", null=True, blank=True)
    # The name others see. Empty until the User sets one, and the Username shows instead.
    display_name = models.CharField("display name", max_length=60, blank=True)
    # FR-PROF-033: how measurements are shown to this User. Storage is always SI.
    units = models.CharField(
        "units", max_length=16, choices=UnitSystem.choices, default=UnitSystem.METRIC
    )
    # FR-SOC-005: applied to each new Workout unless the User picks another.
    default_visibility = models.CharField(
        "default visibility",
        max_length=16,
        choices=Visibility.choices,
        default=Visibility.FOLLOWERS,
    )

    # FR-SOC-003: while on, a new Follow waits as a Follow Request for this User to answer.
    approve_followers = models.BooleanField("approve followers", default=False)

    objects: ClassVar[UserManager] = UserManager()

    class Meta(AbstractUser.Meta):
        constraints = (
            # Username and Email are each unique ignoring case (FR-AUTH-002).
            models.UniqueConstraint(
                Lower("username"),
                name="accounts_user_username_ci_unique",
                violation_error_message="That Username is already taken.",
            ),
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
                violation_error_message="That Email is already in use.",
            ),
            models.CheckConstraint(
                condition=~models.Q(email=""),
                name="accounts_user_email_required",
                violation_error_message="Every User needs an Email.",
            ),
            models.CheckConstraint(
                condition=~models.Q(username__contains="@"),
                name="accounts_user_username_has_no_at_sign",
                violation_error_message="A Username cannot contain @.",
            ),
        )

    @property
    def is_email_verified(self) -> bool:
        """Whether the User has verified their Email and so may sign in."""
        return self.email_verified_at is not None
