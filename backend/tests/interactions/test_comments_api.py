"""Tests for Comments: reading, adding and deleting them, and who may do each."""

from datetime import timedelta
from typing import Any

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from interactions.models import Comment
from social.constants import Visibility
from tests.factories import BlockFactory, CommentFactory, FollowFactory, WorkoutFactory


def comments_url(workout_id: int) -> str:
    """Return the URL listing and adding a Workout's Comments.

    Args:
        workout_id: The Workout's id.

    Returns:
        The URL.
    """
    return reverse("interactions:comments", args=[workout_id])


def latest_url(workout_id: int) -> str:
    """Return the URL of a Workout's latest Comments, for its Workout Card.

    Args:
        workout_id: The Workout's id.

    Returns:
        The URL.
    """
    return reverse("interactions:latest-comments", args=[workout_id])


def comment_url(comment_id: int) -> str:
    """Return the URL that deletes one Comment.

    Args:
        comment_id: The Comment's id.

    Returns:
        The URL.
    """
    return reverse("interactions:comment", args=[comment_id])


def bodies(items: list[dict[str, Any]]) -> list[str]:
    """Return the text of each Comment, in order.

    Args:
        items: Serialized Comments.

    Returns:
        Their bodies.
    """
    return [item["body"] for item in items]


def comments_in_order(workout_id: int, count: int) -> list[Comment]:
    """Create Comments on one Workout, each a minute after the one before.

    Args:
        workout_id: The Workout to comment on.
        count: How many Comments to create.

    Returns:
        The Comments, oldest first.
    """
    start = timezone.now() - timedelta(hours=1)
    comments = CommentFactory.create_batch(count, workout_id=workout_id)
    for minutes, comment in enumerate(comments):
        comment.created_at = start + timedelta(minutes=minutes)
        comment.save(update_fields=["created_at"])
    return comments


@pytest.mark.django_db
@pytest.mark.parametrize(
    "url", [comments_url(1), latest_url(1), comment_url(1)], ids=["list", "latest", "one"]
)
def test_visitor_is_refused(api_client: APIClient, url: str) -> None:
    """Comments need a signed-in User."""
    # FR-AUTH-009
    response = api_client.get(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_comments_are_oldest_first(signed_in_client: APIClient) -> None:
    """A Workout's Comments are listed oldest first, with each author's name."""
    # FR-INT-004
    workout = WorkoutFactory.create()
    first, second = comments_in_order(workout.pk, 2)

    body = signed_in_client.get(comments_url(workout.pk)).json()

    assert bodies(body["results"]) == [first.body, second.body]
    assert body["results"][0]["author"]["username"] == first.author.username


def test_comments_page_twenty_at_a_time(signed_in_client: APIClient) -> None:
    """Comments come 20 at a time, and the next page carries on."""
    workout = WorkoutFactory.create()
    comments = comments_in_order(workout.pk, 25)

    first = signed_in_client.get(comments_url(workout.pk)).json()
    second = signed_in_client.get(first["next"]).json()

    assert bodies(first["results"]) == [c.body for c in comments[:20]]
    assert bodies(second["results"]) == [c.body for c in comments[20:]]


def test_latest_comments_are_the_last_three_oldest_first(signed_in_client: APIClient) -> None:
    """A Workout Card shows the three latest Comments, the oldest of them first."""
    # FR-FEED-005
    workout = WorkoutFactory.create()
    comments = comments_in_order(workout.pk, 5)

    response = signed_in_client.get(latest_url(workout.pk))

    assert bodies(response.json()) == [c.body for c in comments[2:]]


@pytest.mark.parametrize("viewer_is_blocker", [True, False])
def test_comments_leave_out_authors_across_a_block(
    signed_in_client: APIClient, user: User, viewer_is_blocker: bool
) -> None:
    """Comments by Users on either side of a Block are not shown or counted."""
    workout = WorkoutFactory.create()
    hidden = CommentFactory.create(workout=workout)
    shown = CommentFactory.create(workout=workout)
    if viewer_is_blocker:
        BlockFactory.create(blocker=user, blocked=hidden.author)
    else:
        BlockFactory.create(blocker=hidden.author, blocked=user)

    listed = signed_in_client.get(comments_url(workout.pk)).json()["results"]
    latest = signed_in_client.get(latest_url(workout.pk)).json()
    detail = signed_in_client.get(reverse("workouts:detail", args=[workout.pk])).json()

    assert bodies(listed) == [shown.body]
    assert bodies(latest) == [shown.body]
    assert detail["comment_count"] == 1


@pytest.mark.parametrize(
    "workout_kwargs",
    [{"visibility": Visibility.FOLLOWERS}, {"visibility": Visibility.ONLY_ME}, {"failed": True}],
)
def test_comments_of_a_hidden_workout_are_not_found(
    signed_in_client: APIClient, workout_kwargs: dict[str, Any]
) -> None:
    """A Workout the viewer cannot see has no Comments to read or add to."""
    # NFR-SEC-005, FR-SOC-008
    workout = WorkoutFactory.create(**workout_kwargs)
    CommentFactory.create(workout=workout)

    read = signed_in_client.get(comments_url(workout.pk))
    added = signed_in_client.post(comments_url(workout.pk), {"body": "Hi"}, format="json")

    assert read.status_code == status.HTTP_404_NOT_FOUND
    assert added.status_code == status.HTTP_404_NOT_FOUND
    assert Comment.objects.count() == 1


def test_add_a_comment(signed_in_client: APIClient, user: User) -> None:
    """A User can Comment on a Workout they can see."""
    # FR-INT-003
    follow = FollowFactory.create(follower=user)
    workout = WorkoutFactory.create(owner=follow.followed, visibility=Visibility.FOLLOWERS)

    response = signed_in_client.post(
        comments_url(workout.pk), {"body": "  Great pace!  "}, format="json"
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["body"] == "Great pace!"
    assert response.json()["can_delete"] is True
    assert Comment.objects.get().author == user


@pytest.mark.parametrize("text", ["", "   ", "x" * 501])
def test_comment_must_be_one_to_500_characters(signed_in_client: APIClient, text: str) -> None:
    """A Comment is 1 to 500 characters of text, ignoring surrounding spaces."""
    # FR-INT-003
    workout = WorkoutFactory.create()

    response = signed_in_client.post(comments_url(workout.pk), {"body": text}, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "body" in response.json()


def test_comment_may_be_exactly_500_characters(signed_in_client: APIClient) -> None:
    """500 characters is the longest Comment allowed."""
    workout = WorkoutFactory.create()

    response = signed_in_client.post(comments_url(workout.pk), {"body": "x" * 500}, format="json")

    assert response.status_code == status.HTTP_201_CREATED


def test_cannot_comment_when_comments_are_off(signed_in_client: APIClient) -> None:
    """A Workout whose owner turned comments off takes no new Comment."""
    # FR-INT-006
    workout = WorkoutFactory.create(allow_comments=False)
    kept = CommentFactory.create(workout=workout)

    added = signed_in_client.post(comments_url(workout.pk), {"body": "Hi"}, format="json")
    listed = signed_in_client.get(comments_url(workout.pk)).json()["results"]

    assert added.status_code == status.HTTP_403_FORBIDDEN
    # Earlier Comments stay visible.
    assert bodies(listed) == [kept.body]


def test_cannot_comment_across_a_block(signed_in_client: APIClient, user: User) -> None:
    """A blocked User cannot Comment on the blocker's Workouts."""
    # FR-SOC-012
    workout = WorkoutFactory.create()
    BlockFactory.create(blocker=workout.owner, blocked=user)

    response = signed_in_client.post(comments_url(workout.pk), {"body": "Hi"}, format="json")

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_author_deletes_their_comment(signed_in_client: APIClient, user: User) -> None:
    """A Comment's author can delete it."""
    # FR-INT-005
    comment = CommentFactory.create(author=user)

    response = signed_in_client.delete(comment_url(comment.pk))

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not Comment.objects.exists()


def test_owner_deletes_any_comment_on_their_workout(
    signed_in_client: APIClient, user: User
) -> None:
    """A Workout's owner can delete anyone's Comment on it."""
    # FR-INT-005
    comment = CommentFactory.create(workout__owner=user)

    listed = signed_in_client.get(comments_url(comment.workout.pk)).json()["results"]
    response = signed_in_client.delete(comment_url(comment.pk))

    assert listed[0]["can_delete"] is True
    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not Comment.objects.exists()


def test_others_cannot_delete_a_comment(signed_in_client: APIClient) -> None:
    """Anyone but the author and the Workout owner is refused."""
    # FR-INT-005
    comment = CommentFactory.create()

    listed = signed_in_client.get(comments_url(comment.workout.pk)).json()["results"]
    response = signed_in_client.delete(comment_url(comment.pk))

    assert listed[0]["can_delete"] is False
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert Comment.objects.exists()


def test_comment_on_a_hidden_workout_cannot_be_deleted(
    signed_in_client: APIClient, user: User
) -> None:
    """A Comment the viewer can no longer see answers 404, even their own."""
    # FR-SOC-008
    comment = CommentFactory.create(author=user, workout__visibility=Visibility.ONLY_ME)

    response = signed_in_client.delete(comment_url(comment.pk))

    assert response.status_code == status.HTTP_404_NOT_FOUND
