"""Tests for the Feed: the viewer's own Workouts and those of the Users they follow.

Follow does not exist yet, so for now the Feed holds the viewer's own Ready
Workouts. The followed Users' cases arrive with the Follow model.
"""

from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from social.constants import Visibility
from tests.factories import UserFactory, WorkoutFactory


def ids(page: dict[str, Any]) -> list[int]:
    """Return the Workout ids on one page of the Feed, in order.

    Args:
        page: A decoded page of the Feed.

    Returns:
        The ids, in the order the page lists them.
    """
    return [item["id"] for item in page["results"]]


@pytest.mark.django_db
def test_visitor_is_refused_the_feed(api_client: APIClient) -> None:
    """The Feed needs a signed-in User."""
    # FR-AUTH-009
    response = api_client.get(reverse("workouts:feed"))

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.parametrize("visibility", list(Visibility))
def test_feed_shows_my_own_workouts_at_any_visibility(
    signed_in_client: APIClient, user: User, visibility: str
) -> None:
    """The viewer's own Ready Workouts are in their Feed, Only Me ones included."""
    # FR-FEED-002
    workout = WorkoutFactory.create(owner=user, visibility=visibility)

    response = signed_in_client.get(reverse("workouts:feed"))

    assert response.status_code == status.HTTP_200_OK
    assert ids(response.json()) == [workout.pk]


def test_feed_is_newest_first(signed_in_client: APIClient, user: User) -> None:
    """The Feed is ordered by start time, newest first."""
    # FR-FEED-003
    newest, next_newest = WorkoutFactory.create_batch(2, owner=user)

    response = signed_in_client.get(reverse("workouts:feed"))

    # The factory gives each later Workout an earlier start time.
    assert ids(response.json()) == [newest.pk, next_newest.pk]


@pytest.mark.parametrize("state", ["processing", "failed"])
def test_feed_leaves_out_my_unfinished_workouts(
    signed_in_client: APIClient, user: User, state: str
) -> None:
    """Processing and Failed Workouts stay in My Workouts, out of the Feed."""
    # FR-WKT-008
    WorkoutFactory.create(owner=user, **{state: True})

    response = signed_in_client.get(reverse("workouts:feed"))

    assert ids(response.json()) == []


def test_feed_leaves_out_users_i_do_not_follow(signed_in_client: APIClient) -> None:
    """Another User's Everyone Workout is not in the Feed unless the viewer follows them."""
    # FR-FEED-002
    WorkoutFactory.create(owner=UserFactory.create(), visibility=Visibility.EVERYONE)

    response = signed_in_client.get(reverse("workouts:feed"))

    assert ids(response.json()) == []


def test_feed_loads_twenty_at_a_time(signed_in_client: APIClient, user: User) -> None:
    """A page holds 20 Workouts, and the next page carries on without gaps."""
    # FR-FEED-004
    workouts = WorkoutFactory.create_batch(25, owner=user)

    first = signed_in_client.get(reverse("workouts:feed")).json()
    second = signed_in_client.get(first["next"]).json()

    assert ids(first) == [w.pk for w in workouts[:20]]
    assert ids(second) == [w.pk for w in workouts[20:]]
    assert second["next"] is None
