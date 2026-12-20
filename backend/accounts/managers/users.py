from typing import TYPE_CHECKING

from django.contrib.auth.models import UserManager as DjangoUserManager
from django.utils import timezone

if TYPE_CHECKING:
    from accounts.models import User


class UserManager(DjangoUserManager["User"]):
    """Creates Users. A superuser's Email counts as verified, so an operator can sign in."""

    def create_superuser(
        self,
        username: str,
        email: str | None = None,
        password: str | None = None,
        **extra_fields: object,
    ) -> "User":
        """Create a superuser whose Email needs no verification link.

        Args:
            username: The superuser's Username.
            email: The superuser's Email.
            password: The superuser's password.
            **extra_fields: Any other User fields.

        Returns:
            The saved superuser.
        """
        extra_fields.setdefault("email_verified_at", timezone.now())
        return super().create_superuser(username, email, password, **extra_fields)
