"""Tests for My Workouts: the signed-in User's own Workouts, 20 at a time."""

from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from social.constants import Visibility
from tests.factories import UserFactory, WorkoutFactory


def ids(page: dict[str, Any]) -> list[int]:
    """Return the Workout ids on one page of results, in order.

    Args:
        page: A decoded page of My Workouts.

    Returns:
        The ids, in the order the page lists them.
    """
    return [item["id"] for item in page["results"]]


@pytest.mark.django_db
def test_visitor_is_refused_my_workouts(api_client: APIClient) -> None:
    """My Workouts needs a signed-in User."""
    response = api_client.get(reverse("workouts:mine"))

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_my_workouts_lists_only_my_own_newest_first(
    signed_in_client: APIClient, user: User
) -> None:
    """Other Users' Workouts never appear, even public ones."""
    # FR-FEED-008, FR-FEED-003
    newest, next_newest = WorkoutFactory.create_batch(2, owner=user, visibility=Visibility.ONLY_ME)
    WorkoutFactory.create(owner=UserFactory.create(), visibility=Visibility.EVERYONE)

    response = signed_in_client.get(reverse("workouts:mine"))

    assert response.status_code == status.HTTP_200_OK
    # The factory gives each later Workout an earlier start time.
    assert ids(response.json()) == [newest.pk, next_newest.pk]


def test_my_workouts_puts_unfinished_uploads_first(signed_in_client: APIClient, user: User) -> None:
    """A Processing Workout has no start time yet and sits at the top as a placeholder."""
    # FR-WKT-008
    ready = WorkoutFactory.create(owner=user)
    processing = WorkoutFactory.create(owner=user, processing=True)

    response = signed_in_client.get(reverse("workouts:mine"))

    assert ids(response.json()) == [processing.pk, ready.pk]


def test_my_workouts_loads_twenty_at_a_time(signed_in_client: APIClient, user: User) -> None:
    """A page holds 20 Workouts, and the next page carries on without gaps."""
    # FR-FEED-004
    workouts = WorkoutFactory.create_batch(25, owner=user)

    first = signed_in_client.get(reverse("workouts:mine")).json()
    second = signed_in_client.get(first["next"]).json()

    assert ids(first) == [w.pk for w in workouts[:20]]
    assert ids(second) == [w.pk for w in workouts[20:]]
    assert second["next"] is None


def test_paging_neither_skips_nor_repeats_when_a_workout_is_added(
    signed_in_client: APIClient, user: User
) -> None:
    """A Workout entered between pages does not shift the next page."""
    # FR-FEED-004
    workouts = WorkoutFactory.create_batch(25, owner=user)
    first = signed_in_client.get(reverse("workouts:mine")).json()

    # Newest of all, so it would push every Workout down one place in offset paging.
    WorkoutFactory.create(owner=user, start_time=workouts[0].start_time)
    second = signed_in_client.get(first["next"]).json()

    assert ids(second) == [w.pk for w in workouts[20:]]
