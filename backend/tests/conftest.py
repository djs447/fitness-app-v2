"""Shared pytest fixtures for the API tests."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from django.conf import settings
from django.core.cache import cache
from django.core.files.storage import FileSystemStorage
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User
from tests.factories import UserFactory
from workouts.models import Workout

TEST_CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


@pytest.fixture(autouse=True)
def isolated_cache() -> Iterator[None]:
    """Give each test its own empty in-memory cache instead of the shared Redis one.

    Yields:
        Nothing; the cache is cleared again after the test.
    """
    with override_settings(CACHES=TEST_CACHES):
        cache.clear()
        yield
        cache.clear()


@pytest.fixture
def api_client() -> APIClient:
    """Return an API client with no signed-in User.

    Returns:
        A DRF test client that enforces CSRF checks, like a browser would.
    """
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def user(db: None) -> User:
    """Return a saved User built by UserFactory.

    Args:
        db: pytest-django's fixture that enables database access.

    Returns:
        A persisted User with the factory's default password.
    """
    created: User = UserFactory.create()
    return created


@pytest.fixture
def signed_in_client(api_client: APIClient, user: User) -> APIClient:
    """Return an API client signed in as `user` through a real session.

    Like the SPA, it fetches the CSRF cookie and echoes it in X-CSRFToken on
    every request, so unsafe requests pass the CSRF check that stays enforced.

    Args:
        api_client: The anonymous client to sign in.
        user: The User to sign in as.

    Returns:
        The same client, now carrying the User's session cookie and CSRF token.
    """
    api_client.force_login(user)
    api_client.get(reverse("accounts:csrf"))
    api_client.credentials(HTTP_X_CSRFTOKEN=api_client.cookies[settings.CSRF_COOKIE_NAME].value)
    return api_client


@pytest.fixture(autouse=True)
def private_fit_storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FileSystemStorage:
    """Store each test's .FIT files in its own temporary folder, never in FIT_FILES_ROOT.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: pytest's fixture for undoing the swap after the test.

    Returns:
        The storage the Workout's fit_file field now writes to.
    """
    storage = FileSystemStorage(location=tmp_path / "fit-files", base_url=None)
    monkeypatch.setattr(Workout._meta.get_field("fit_file"), "storage", storage)
    return storage
