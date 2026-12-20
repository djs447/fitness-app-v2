"""Tests for the User model."""

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.constants import UnitSystem
from accounts.models import User
from social.constants import Visibility
from tests.factories import DEFAULT_PASSWORD, UserFactory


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


@pytest.mark.django_db
def test_usernames_differing_only_in_case_cannot_both_exist() -> None:
    """The database refuses a second Username that matches another ignoring case."""
    # FR-AUTH-002
    UserFactory.create(username="SamRuns")

    with pytest.raises(IntegrityError), transaction.atomic():
        UserFactory.create(username="samruns")


@pytest.mark.django_db
def test_emails_differing_only_in_case_cannot_both_exist() -> None:
    """The database refuses a second Email that matches another ignoring case."""
    # FR-AUTH-002
    UserFactory.create(email="sam@example.com")

    with pytest.raises(IntegrityError), transaction.atomic():
        UserFactory.create(email="SAM@Example.com")


@pytest.mark.django_db
def test_validation_reports_a_username_taken_in_another_case() -> None:
    """Model validation, as the admin runs it, names a case-insensitive clash."""
    UserFactory.create(username="SamRuns")
    duplicate = UserFactory.build(username="SAMRUNS")

    with pytest.raises(ValidationError) as excinfo:
        duplicate.full_clean()

    assert "already taken" in str(excinfo.value)


@pytest.mark.django_db
def test_user_must_have_an_email() -> None:
    """The database refuses a User with a blank Email."""
    with pytest.raises(IntegrityError), transaction.atomic():
        UserFactory.create(email="")


@pytest.mark.django_db
def test_username_may_not_contain_an_at_sign() -> None:
    """A Username never contains "@", so sign-in can tell it apart from an Email."""
    candidate = UserFactory.build(username="sam@runs")

    with pytest.raises(ValidationError) as excinfo:
        candidate.full_clean()
    assert "username" in excinfo.value.message_dict

    with pytest.raises(IntegrityError), transaction.atomic():
        candidate.save()


@pytest.mark.django_db
def test_new_user_starts_with_an_unverified_email() -> None:
    """An account made through the manager has not verified its Email yet."""
    created = User.objects.create_user(
        username="newcomer", email="newcomer@example.com", password=DEFAULT_PASSWORD
    )

    assert created.email_verified_at is None
    assert not created.is_email_verified


@pytest.mark.django_db
def test_superuser_is_created_with_a_verified_email() -> None:
    """A superuser from createsuperuser can sign in without an Email link."""
    created = User.objects.create_superuser(
        username="operator", email="operator@example.com", password=DEFAULT_PASSWORD
    )

    assert created.email_verified_at is not None
    assert created.is_email_verified


@pytest.mark.django_db
def test_admin_can_mark_emails_verified() -> None:
    """A site operator can verify Users' Emails from the admin list (C-005)."""
    operator = UserFactory.create(is_staff=True, is_superuser=True)
    pending = UserFactory.create(unverified=True)
    client = APIClient()
    client.force_login(operator)

    client.post(
        reverse("admin:accounts_user_changelist"),
        {"action": "mark_email_verified", "_selected_action": [pending.pk]},
    )

    pending.refresh_from_db()
    assert pending.is_email_verified


@pytest.mark.django_db
def test_new_user_starts_with_metric_units_and_followers_visibility() -> None:
    """A new User's preferences start at the SRD defaults."""
    # FR-PROF-033, FR-SOC-005
    created = User.objects.create_user(
        username="defaults", email="defaults@example.com", password=DEFAULT_PASSWORD
    )

    assert created.units == UnitSystem.METRIC
    assert created.default_visibility == Visibility.FOLLOWERS
