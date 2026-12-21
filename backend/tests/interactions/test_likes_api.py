"""Tests for Likes: liking, unliking, the likers list and the counts on Workouts."""

from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from interactions.models import Like
from social.constants import FollowState, Visibility
from tests.factories import (
    BlockFactory,
    FollowFactory,
    LikeFactory,
    UserFactory,
    WorkoutFactory,
)


def like_url(workout_id: int) -> str:
    """Return the URL that likes and unlikes a Workout.

    Args:
        workout_id: The Workout's id.

    Returns:
        The URL.
    """
    return reverse("interactions:like", args=[workout_id])


def likers_url(workout_id: int) -> str:
    """Return the URL listing who Liked a Workout.

    Args:
        workout_id: The Workout's id.

    Returns:
        The URL.
    """
    return reverse("interactions:likers", args=[workout_id])


def usernames(page: dict[str, Any]) -> list[str]:
    """Return the Usernames on one page of likers, in order.

    Args:
        page: A decoded page of likers.

    Returns:
        The Usernames.
    """
    return [item["username"] for item in page["results"]]


@pytest.mark.django_db
@pytest.mark.parametrize("url", [like_url(1), likers_url(1)])
def test_visitor_is_refused(api_client: APIClient, url: str) -> None:
    """Liking and the likers list need a signed-in User."""
    # FR-AUTH-009
    response = api_client.get(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_like_a_workout_i_can_see(signed_in_client: APIClient, user: User) -> None:
    """Liking a visible Workout adds one Like and answers with the new count."""
    # FR-INT-001
    workout = WorkoutFactory.create(visibility=Visibility.EVERYONE)

    response = signed_in_client.put(like_url(workout.pk))

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"like_count": 1, "viewer_has_liked": True}
    assert Like.objects.filter(user=user, workout=workout).exists()


def test_liking_twice_keeps_one_like(signed_in_client: APIClient) -> None:
    """A User Likes a Workout at most once."""
    # FR-INT-001
    workout = WorkoutFactory.create()

    signed_in_client.put(like_url(workout.pk))
    response = signed_in_client.put(like_url(workout.pk))

    assert response.json() == {"like_count": 1, "viewer_has_liked": True}
    assert Like.objects.count() == 1


def test_like_my_own_workout(signed_in_client: APIClient, user: User) -> None:
    """The owner may Like their own Workout too."""
    workout = WorkoutFactory.create(owner=user, visibility=Visibility.ONLY_ME)

    response = signed_in_client.put(like_url(workout.pk))

    assert response.status_code == status.HTTP_200_OK


def test_unlike(signed_in_client: APIClient, user: User) -> None:
    """Removing a Like takes it away and answers with the new count."""
    # FR-INT-001
    like = LikeFactory.create(user=user)
    LikeFactory.create(workout=like.workout)

    response = signed_in_client.delete(like_url(like.workout.pk))

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"like_count": 1, "viewer_has_liked": False}
    assert not Like.objects.filter(user=user).exists()


@pytest.mark.parametrize(
    "workout_kwargs",
    [
        {"visibility": Visibility.FOLLOWERS},
        {"visibility": Visibility.ONLY_ME},
        {"processing": True},
        {"failed": True},
    ],
)
def test_cannot_like_a_workout_i_cannot_see(
    signed_in_client: APIClient, workout_kwargs: dict[str, Any]
) -> None:
    """A Workout the viewer cannot see answers 404, as if it did not exist."""
    # FR-INT-001, NFR-SEC-005
    workout = WorkoutFactory.create(**workout_kwargs)

    response = signed_in_client.put(like_url(workout.pk))

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert not Like.objects.exists()


def test_cannot_like_my_own_unfinished_workout(signed_in_client: APIClient, user: User) -> None:
    """A Processing Workout takes no Likes, even from its owner."""
    # FR-WKT-008
    workout = WorkoutFactory.create(owner=user, processing=True)

    response = signed_in_client.put(like_url(workout.pk))

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_follower_can_like_a_followers_workout(signed_in_client: APIClient, user: User) -> None:
    """An accepted Follower may Like a Followers Workout."""
    follow = FollowFactory.create(follower=user)
    workout = WorkoutFactory.create(owner=follow.followed, visibility=Visibility.FOLLOWERS)

    response = signed_in_client.put(like_url(workout.pk))

    assert response.status_code == status.HTTP_200_OK


@pytest.mark.parametrize("viewer_is_blocker", [True, False])
def test_cannot_like_across_a_block(
    signed_in_client: APIClient, user: User, viewer_is_blocker: bool
) -> None:
    """Neither side of a Block may Like the other's Workouts."""
    # FR-SOC-012
    workout = WorkoutFactory.create()
    if viewer_is_blocker:
        BlockFactory.create(blocker=user, blocked=workout.owner)
    else:
        BlockFactory.create(blocker=workout.owner, blocked=user)

    response = signed_in_client.put(like_url(workout.pk))

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_likers_are_newest_first_with_follow_state(signed_in_client: APIClient, user: User) -> None:
    """The likers list shows the newest Like first, each with a Follow state."""
    # FR-INT-002, FR-SOC-010
    workout = WorkoutFactory.create()
    older = LikeFactory.create(workout=workout)
    newer = LikeFactory.create(workout=workout)
    FollowFactory.create(follower=user, followed=older.user)

    body = signed_in_client.get(likers_url(workout.pk)).json()

    assert usernames(body) == [newer.user.username, older.user.username]
    assert [item["follow_state"] for item in body["results"]] == [
        FollowState.NOT_FOLLOWING,
        FollowState.FOLLOWING,
    ]


@pytest.mark.parametrize("viewer_is_blocker", [True, False])
def test_likers_leave_out_users_across_a_block(
    signed_in_client: APIClient, user: User, viewer_is_blocker: bool
) -> None:
    """Likers on either side of a Block with the viewer are not listed or counted."""
    # FR-INT-002
    workout = WorkoutFactory.create()
    hidden = LikeFactory.create(workout=workout)
    shown = LikeFactory.create(workout=workout)
    if viewer_is_blocker:
        BlockFactory.create(blocker=user, blocked=hidden.user)
    else:
        BlockFactory.create(blocker=hidden.user, blocked=user)

    likers = signed_in_client.get(likers_url(workout.pk)).json()
    detail = signed_in_client.get(reverse("workouts:detail", args=[workout.pk])).json()

    assert usernames(likers) == [shown.user.username]
    assert detail["like_count"] == 1


def test_likers_of_a_hidden_workout_are_not_found(signed_in_client: APIClient) -> None:
    """The likers of a Workout the viewer cannot see answer 404."""
    # NFR-SEC-005
    like = LikeFactory.create(workout__visibility=Visibility.ONLY_ME)

    response = signed_in_client.get(likers_url(like.workout.pk))

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_likers_page_twenty_at_a_time(signed_in_client: APIClient) -> None:
    """The likers list comes 20 at a time."""
    workout = WorkoutFactory.create()
    LikeFactory.create_batch(25, workout=workout)

    first = signed_in_client.get(likers_url(workout.pk)).json()
    second = signed_in_client.get(first["next"]).json()

    assert len(first["results"]) == 20
    assert len(second["results"]) == 5
    assert set(usernames(first)).isdisjoint(usernames(second))


def test_feed_cards_carry_counts_and_my_like(signed_in_client: APIClient, user: User) -> None:
    """Each Workout in the Feed says how many Like and Comment it, and if the viewer Liked it."""
    # FR-FEED-005
    liked = WorkoutFactory.create(owner=user)
    LikeFactory.create(workout=liked, user=user)
    LikeFactory.create(workout=liked)
    other = WorkoutFactory.create(owner=user)
    LikeFactory.create(workout=other, user=UserFactory.create())

    results = signed_in_client.get(reverse("workouts:feed")).json()["results"]

    counts = {
        item["id"]: (item["like_count"], item["comment_count"], item["viewer_has_liked"])
        for item in results
    }
    assert counts == {liked.pk: (2, 0, True), other.pk: (1, 0, False)}


def test_my_workouts_carry_counts(signed_in_client: APIClient, user: User) -> None:
    """My Workouts carries the same counts as the Feed."""
    workout = WorkoutFactory.create(owner=user)
    LikeFactory.create(workout=workout)

    results = signed_in_client.get(reverse("workouts:mine")).json()["results"]

    assert results[0]["like_count"] == 1
