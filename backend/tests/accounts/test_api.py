"""Tests for the accounts API: the current-User endpoint and the CSRF cookie."""

import pytest
from django.conf import settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from social.constants import FollowStatus
from tests.factories import FollowFactory


@pytest.mark.django_db
def test_visitor_is_refused_the_current_user(api_client: APIClient) -> None:
    """A visitor who is not signed in gets no account data."""
    # FR-AUTH-009
    response = api_client.get(reverse("accounts:me"))

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_signed_in_user_gets_their_own_account(signed_in_client: APIClient, user: User) -> None:
    """The signed-in User receives their account and the preferences the SPA starts from."""
    response = signed_in_client.get(reverse("accounts:me"))

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "id": user.pk,
        "username": user.username,
        "display_name": user.display_name,
        "units": user.units,
        "default_visibility": user.default_visibility,
    }


@pytest.mark.django_db
def test_csrf_endpoint_sets_the_csrf_cookie_for_a_visitor(api_client: APIClient) -> None:
    """The SPA can fetch a CSRF cookie before it signs in."""
    response = api_client.get(reverse("accounts:csrf"))

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert settings.CSRF_COOKIE_NAME in response.cookies


@pytest.mark.django_db
def test_visitor_is_refused_settings(api_client: APIClient) -> None:
    """Settings need a signed-in User."""
    # FR-AUTH-009
    response = api_client.get(reverse("accounts:settings"))

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_settings_start_with_approve_followers_off(signed_in_client: APIClient) -> None:
    """A new User's Follows take effect at once until they turn Approve Followers on."""
    # FR-SOC-002
    response = signed_in_client.get(reverse("accounts:settings"))

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"approve_followers": False}


def test_turn_approve_followers_on(signed_in_client: APIClient, user: User) -> None:
    """A User can turn Approve Followers on from Settings."""
    # FR-SOC-003
    response = signed_in_client.patch(
        reverse("accounts:settings"), {"approve_followers": True}, format="json"
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"approve_followers": True}
    user.refresh_from_db()
    assert user.approve_followers


def test_turning_approve_followers_off_accepts_requests(
    signed_in_client: APIClient, user: User
) -> None:
    """Switching the setting off from Settings lets every waiting requester follow."""
    user.approve_followers = True
    user.save()
    request = FollowFactory.create(followed=user, requested=True)

    signed_in_client.patch(
        reverse("accounts:settings"), {"approve_followers": False}, format="json"
    )

    request.refresh_from_db()
    assert request.status == FollowStatus.ACCEPTED
