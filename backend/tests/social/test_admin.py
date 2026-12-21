"""Tests for managing Follows and Blocks through the Django admin (C-005)."""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from social.constants import FollowStatus
from social.models import Block, Follow
from tests.factories import FollowFactory, UserFactory


@pytest.fixture
def operator_client(db: None) -> APIClient:
    """Return a client signed in as a site operator.

    Args:
        db: pytest-django's fixture that enables database access.

    Returns:
        A client with a superuser's session.
    """
    client = APIClient()
    client.force_login(UserFactory.create(is_staff=True, is_superuser=True))
    return client


def test_admin_block_removes_follows_between_the_pair(operator_client: APIClient) -> None:
    """A Block added in the admin removes Follows both ways, as the API's would."""
    # FR-SOC-011
    follow = FollowFactory.create()
    FollowFactory.create(follower=follow.followed, followed=follow.follower)

    operator_client.post(
        reverse("admin:social_block_add"),
        {"blocker": follow.followed.pk, "blocked": follow.follower.pk},
    )

    assert Block.objects.filter(blocker=follow.followed, blocked=follow.follower).exists()
    assert not Follow.objects.exists()


def test_admin_can_accept_follow_requests(operator_client: APIClient) -> None:
    """An operator can accept selected Follow Requests from the admin list."""
    # FR-SOC-003
    request = FollowFactory.create(requested=True)

    operator_client.post(
        reverse("admin:social_follow_changelist"),
        {"action": "accept_requests", "_selected_action": [request.pk]},
    )

    request.refresh_from_db()
    assert request.status == FollowStatus.ACCEPTED

