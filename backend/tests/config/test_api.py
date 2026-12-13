"""Tests for project-level endpoints and API defaults."""

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_health_check_is_open_to_visitors(api_client: APIClient) -> None:
    """The health check answers without a signed-in User, for uptime monitoring."""
    response = api_client.get(reverse("health"))

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"status": "ok"}


def test_session_expires_after_two_weeks_without_activity(signed_in_client: APIClient) -> None:
    """Each signed-in request pushes the session expiry two weeks ahead."""
    # NFR-SEC-004
    response = signed_in_client.get(reverse("accounts:me"))

    session_cookie = response.cookies["sessionid"]
    assert session_cookie["max-age"] == 14 * 24 * 60 * 60
