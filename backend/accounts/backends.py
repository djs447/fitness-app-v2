from typing import Any

from asgiref.sync import sync_to_async
from django.contrib.auth.backends import ModelBackend
from django.http import HttpRequest

from accounts.models import User


class UsernameOrEmailBackend(ModelBackend):
    """Signs a User in with their Username or their Email, ignoring case (FR-AUTH-003).

    Usernames never contain "@", so an identifier with "@" is always an Email.
    Email verification is checked by the sign-in view, which needs to tell the
    User why they were refused.
    """

    def authenticate(
        self,
        request: HttpRequest | None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,  # noqa: ANN401  # matches ModelBackend's signature
    ) -> User | None:
        """Return the User the identifier and password belong to, if any.

        Args:
            request: The sign-in request, if there is one.
            username: The Username or Email the visitor typed.
            password: The password the visitor typed.
            **kwargs: Other credentials, unused.

        Returns:
            The matching active User, or None.
        """
        if not username or password is None:
            return None
        identifier = username.strip()
        lookup = "email__iexact" if "@" in identifier else "username__iexact"
        try:
            user = User.objects.get(**{lookup: identifier})
        except User.DoesNotExist:
            # Hash anyway, so an unknown account takes as long as a wrong password.
            User().set_password(password)
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None

    async def aauthenticate(
        self,
        request: HttpRequest | None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,  # noqa: ANN401  # matches ModelBackend's signature
    ) -> User | None:
        """Async form of authenticate, so async callers get the same lookup.

        Args:
            request: The sign-in request, if there is one.
            username: The Username or Email the visitor typed.
            password: The password the visitor typed.
            **kwargs: Other credentials, unused.

        Returns:
            The matching active User, or None.
        """
        return await sync_to_async(self.authenticate)(request, username, password, **kwargs)
