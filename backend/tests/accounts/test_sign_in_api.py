"""Tests for signing in and out through the API."""

from typing import TYPE_CHECKING, Any

import pytest
from django.conf import settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from tests.factories import DEFAULT_PASSWORD, UserFactory

if TYPE_CHECKING:
    # Exists only in the type stubs: a Response with the test client's extras.
    from rest_framework.response import _MonkeyPatchedResponse as Response

SIGN_IN_URL = reverse("accounts:sign-in")
SIGN_OUT_URL = reverse("accounts:sign-out")
ME_URL = reverse("accounts:me")


def post_with_csrf(client: APIClient, url: str, data: dict[str, Any] | None = None) -> "Response":
    """POST as the SPA does: fetch the CSRF cookie, then echo it in X-CSRFToken."""
    if settings.CSRF_COOKIE_NAME not in client.cookies:
        client.get(reverse("accounts:csrf"))
    token = client.cookies[settings.CSRF_COOKIE_NAME].value
    return client.post(url, data or {}, format="json", HTTP_X_CSRFTOKEN=token)


def sign_in(client: APIClient, identifier: str, password: str = DEFAULT_PASSWORD) -> "Response":
    """Attempt to sign in with an identifier and password."""
    return post_with_csrf(client, SIGN_IN_URL, {"identifier": identifier, "password": password})


def is_signed_in(client: APIClient) -> bool:
    """Whether the client's session belongs to a signed-in User."""
    return client.get(ME_URL).status_code == status.HTTP_200_OK


# ---- Signing in (FR-AUTH-003) -------------------------------------------------


@pytest.mark.django_db
def test_user_signs_in_with_their_username(api_client: APIClient, user: User) -> None:
    """The right Username and password start a session and return the account."""
    response = sign_in(api_client, user.username)

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["id"] == user.pk
    assert response.json()["username"] == user.username
    assert is_signed_in(api_client)


@pytest.mark.django_db
def test_user_signs_in_with_their_email_in_any_case(api_client: APIClient) -> None:
    """An Email signs in whatever its case."""
    UserFactory.create(email="sam@example.com")

    response = sign_in(api_client, "  SAM@Example.com ")

    assert response.status_code == status.HTTP_200_OK
    assert is_signed_in(api_client)


@pytest.mark.django_db
def test_user_signs_in_with_their_username_in_any_case(api_client: APIClient) -> None:
    """A Username signs in whatever its case."""
    UserFactory.create(username="SamRuns")

    response = sign_in(api_client, "samruns")

    assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_wrong_password_is_refused(api_client: APIClient, user: User) -> None:
    """A wrong password starts no session."""
    response = sign_in(api_client, user.username, "not-the-password")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["code"] == "invalid_credentials"
    assert not is_signed_in(api_client)


@pytest.mark.django_db
def test_unknown_account_gets_the_same_answer_as_a_wrong_password(
    api_client: APIClient, user: User
) -> None:
    """The response never reveals whether an account exists."""
    wrong_password = sign_in(api_client, user.username, "not-the-password")
    unknown = sign_in(api_client, "nobody-by-this-name")

    assert unknown.status_code == wrong_password.status_code
    assert unknown.json() == wrong_password.json()


@pytest.mark.django_db
def test_deactivated_user_cannot_sign_in(api_client: APIClient) -> None:
    """An inactive account is refused like a wrong password."""
    inactive = UserFactory.create(is_active=False)

    response = sign_in(api_client, inactive.username)

    assert response.json()["code"] == "invalid_credentials"


@pytest.mark.django_db
def test_blank_fields_are_refused(api_client: APIClient) -> None:
    """A request missing its identifier or password is refused."""
    response = post_with_csrf(api_client, SIGN_IN_URL, {"identifier": "", "password": ""})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["code"] == "invalid_credentials"


@pytest.mark.django_db
def test_sign_in_requires_a_csrf_token(api_client: APIClient, user: User) -> None:
    """Another site cannot sign a visitor's browser into an account."""
    response = api_client.post(
        SIGN_IN_URL,
        {"identifier": user.username, "password": DEFAULT_PASSWORD},
        format="json",
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert not is_signed_in(api_client)


# ---- Email verification (FR-AUTH-004) -----------------------------------------


@pytest.mark.django_db
def test_unverified_user_with_the_right_password_is_told_to_verify(
    api_client: APIClient,
) -> None:
    """An account that has not verified its Email cannot sign in yet."""
    pending = UserFactory.create(unverified=True)

    response = sign_in(api_client, pending.username)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()["code"] == "email_not_verified"
    assert not is_signed_in(api_client)


@pytest.mark.django_db
def test_unverified_user_with_a_wrong_password_learns_nothing_more(
    api_client: APIClient,
) -> None:
    """Verification status is only revealed after the right password."""
    pending = UserFactory.create(unverified=True)

    response = sign_in(api_client, pending.username, "not-the-password")

    assert response.json()["code"] == "invalid_credentials"


# ---- Rate limits (NFR-SEC-003) ------------------------------------------------


@pytest.mark.django_db
def test_sixth_attempt_after_five_failures_is_refused(api_client: APIClient, user: User) -> None:
    """After five failures even the right password must wait."""
    for _ in range(5):
        sign_in(api_client, user.username, "not-the-password")

    response = sign_in(api_client, user.username)

    assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    body = response.json()
    assert body["code"] == "rate_limited"
    assert 0 < body["retry_after"] <= 15 * 60
    assert response["Retry-After"] == str(body["retry_after"])
    assert not is_signed_in(api_client)


@pytest.mark.django_db
def test_signing_in_clears_earlier_failures(api_client: APIClient, user: User) -> None:
    """A successful sign-in resets the account's failure count."""
    for _ in range(4):
        sign_in(api_client, user.username, "not-the-password")
    sign_in(api_client, user.username)
    post_with_csrf(api_client, SIGN_OUT_URL)

    sign_in(api_client, user.username, "not-the-password")
    response = sign_in(api_client, user.username)

    assert response.status_code == status.HTTP_200_OK


# ---- Signing out (FR-AUTH-006) ------------------------------------------------


@pytest.mark.django_db
def test_signing_out_ends_the_session(api_client: APIClient, user: User) -> None:
    """After signing out, the session no longer belongs to the User."""
    sign_in(api_client, user.username)

    response = post_with_csrf(api_client, SIGN_OUT_URL)

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not is_signed_in(api_client)


@pytest.mark.django_db
def test_visitor_cannot_sign_out(api_client: APIClient) -> None:
    """Sign-out is only for a signed-in User."""
    response = post_with_csrf(api_client, SIGN_OUT_URL)

    assert response.status_code == status.HTTP_403_FORBIDDEN
