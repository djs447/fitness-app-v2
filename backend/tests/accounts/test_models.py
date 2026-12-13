"""Tests for the User model."""

import pytest
from django.contrib.auth import get_user_model

from accounts.models import User
from tests.factories import DEFAULT_PASSWORD


def test_project_uses_the_accounts_user_model() -> None:
    """The project's User model is the one owned by the accounts app."""
    assert get_user_model() is User


@pytest.mark.django_db
def test_password_is_stored_only_as_an_argon2_hash(user: User) -> None:
    """A password is kept as an Argon2 hash, never as plain text."""
    # NFR-SEC-002
    assert user.password.startswith("argon2$")
    assert DEFAULT_PASSWORD not in user.password
    assert user.check_password(DEFAULT_PASSWORD)
