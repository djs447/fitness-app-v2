"""Tests for the sign-in authentication backend."""

import pytest
from asgiref.sync import async_to_sync
from django.contrib.auth import aauthenticate

from tests.factories import DEFAULT_PASSWORD, UserFactory


@pytest.mark.django_db
@pytest.mark.parametrize("identifier", ["SAMRUNS", "SAM@Example.com"])
def test_async_authentication_accepts_a_username_or_email_in_any_case(identifier: str) -> None:
    """Async callers get the same lookup as sync ones, not Django's inherited one."""
    # FR-AUTH-003
    user = UserFactory.create(username="SamRuns", email="sam@example.com")

    found = async_to_sync(aauthenticate)(username=identifier, password=DEFAULT_PASSWORD)

    assert found == user


@pytest.mark.django_db
def test_async_authentication_refuses_a_wrong_password() -> None:
    """Async authentication finds no User when the password is wrong."""
    UserFactory.create(email="sam@example.com")

    found = async_to_sync(aauthenticate)(username="sam@example.com", password="wrong-password")

    assert found is None
