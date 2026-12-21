"""Tests for Notifications: which actions create them, which undo them, and the API."""

from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from interactions.constants import NotificationKind
from interactions.managers.comments import CommentManager
from interactions.managers.likes import LikeManager
from interactions.models import Notification
from social.managers.blocks import BlockManager
from social.managers.follows import FollowManager
from tests.factories import (
    BlockFactory,
    NotificationFactory,
    UserFactory,
    WorkoutFactory,
)


def kinds_for(recipient: User) -> list[str]:
    """Return the kinds of a User's Notifications, newest first.

    Args:
        recipient: The User notified.

    Returns:
        Their Notification kinds.
    """
    return list(
        Notification.objects.filter(recipient=recipient)
        .order_by("-created_at", "-id")
        .values_list("kind", flat=True)
    )


def kinds(page: dict[str, Any]) -> list[str]:
    """Return the kinds on one page of Notifications, in order.

    Args:
        page: A decoded page of Notifications.

    Returns:
        The kinds.
    """
    return [item["kind"] for item in page["results"]]


@pytest.mark.django_db
def test_follow_notifies_the_followed_user(user: User) -> None:
    """Following someone tells them (FR-INT-007)."""
    other = UserFactory.create()

    FollowManager.follow(user, other)

    assert kinds_for(other) == [NotificationKind.FOLLOW]


@pytest.mark.django_db
def test_follow_request_notifies_the_followed_user(user: User) -> None:
    """Asking to follow someone who approves Followers tells them."""
    # FR-INT-007
    other = UserFactory.create(approve_followers=True)

    FollowManager.follow(user, other)

    assert kinds_for(other) == [NotificationKind.FOLLOW_REQUEST]


@pytest.mark.django_db
def test_following_again_does_not_notify_twice(user: User) -> None:
    """A repeated Follow changes nothing, so it notifies no one again."""
    other = UserFactory.create()

    FollowManager.follow(user, other)
    FollowManager.follow(user, other)

    assert kinds_for(other) == [NotificationKind.FOLLOW]


@pytest.mark.django_db
def test_like_notifies_the_owner(user: User) -> None:
    """Liking a Workout tells its owner, and names the Workout."""
    # FR-INT-007
    workout = WorkoutFactory.create()

    LikeManager.like(user, workout)

    notification = Notification.objects.get()
    assert notification.recipient == workout.owner
    assert notification.kind == NotificationKind.LIKE
    assert notification.workout == workout


@pytest.mark.django_db
def test_comment_notifies_the_owner(user: User) -> None:
    """Commenting on a Workout tells its owner."""
    # FR-INT-007
    workout = WorkoutFactory.create()

    CommentManager.add(user, workout, "Nice!")

    assert kinds_for(workout.owner) == [NotificationKind.COMMENT]


@pytest.mark.django_db
def test_own_actions_notify_no_one(user: User) -> None:
    """Liking or Commenting on one's own Workout creates no Notification."""
    # FR-INT-009
    workout = WorkoutFactory.create(owner=user)

    LikeManager.like(user, workout)
    CommentManager.add(user, workout, "Note to self")

    assert not Notification.objects.exists()


@pytest.mark.django_db
def test_actions_by_a_blocked_user_notify_no_one(user: User) -> None:
    """A User the recipient has blocked creates no Notification for them."""
    # FR-INT-009
    workout = WorkoutFactory.create()
    BlockFactory.create(blocker=workout.owner, blocked=user)

    # The managers trust their callers to have applied access; even so, no
    # Notification crosses the Block.
    LikeManager.like(user, workout)

    assert not Notification.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("by_follower", [True, False], ids=["unfollow", "remove-follower"])
def test_ending_a_follow_removes_its_notification(user: User, by_follower: bool) -> None:
    """A Follow Notification goes once the Follow does, whichever side ends it."""
    other = UserFactory.create()
    FollowManager.follow(user, other)

    if by_follower:
        FollowManager.unfollow(user, other)
    else:
        FollowManager.remove_follower(other, user)

    assert not Notification.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("answer", ["accept", "decline"])
def test_answering_a_request_removes_its_notification(user: User, answer: str) -> None:
    """A Follow Request Notification goes once the request is answered."""
    other = UserFactory.create(approve_followers=True)
    request = FollowManager.follow(user, other)

    getattr(FollowManager, answer)(other, request.pk)

    assert not Notification.objects.exists()


@pytest.mark.django_db
def test_turning_approve_followers_off_removes_request_notifications(user: User) -> None:
    """Requests accepted all at once take their Notifications with them."""
    other = UserFactory.create(approve_followers=True)
    FollowManager.follow(user, other)

    FollowManager.set_approve_followers(other, enabled=False)

    assert not Notification.objects.exists()


@pytest.mark.django_db
def test_unlike_and_deleted_comment_remove_their_notifications(user: User) -> None:
    """Taking back a Like, or deleting a Comment, takes its Notification too."""
    workout = WorkoutFactory.create()
    LikeManager.like(user, workout)
    comment = CommentManager.add(user, workout, "Hi")

    LikeManager.unlike(user, workout)
    CommentManager.delete(user, comment)

    assert not Notification.objects.exists()


@pytest.mark.django_db
def test_deleting_a_workout_removes_its_notifications() -> None:
    """A Workout's Notifications are deleted with it (FR-WKT-026)."""
    workout = WorkoutFactory.create()
    NotificationFactory.create(recipient=workout.owner, workout=workout)

    workout.delete()

    assert not Notification.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", ["notifications", "notifications-unread-count"])
def test_visitor_is_refused(api_client: APIClient, url_name: str) -> None:
    """Notifications need a signed-in User."""
    # FR-AUTH-009
    response = api_client.get(reverse(f"interactions:{url_name}"))

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_list_shows_my_notifications_newest_first(signed_in_client: APIClient, user: User) -> None:
    """The list holds only the viewer's Notifications, newest first, with what each concerns."""
    # FR-INT-008
    workout = WorkoutFactory.create(owner=user)
    older = NotificationFactory.create(recipient=user, kind=NotificationKind.LIKE)
    newer = NotificationFactory.create(
        recipient=user, kind=NotificationKind.COMMENT, workout=workout
    )
    NotificationFactory.create()

    body = signed_in_client.get(reverse("interactions:notifications")).json()

    assert [item["id"] for item in body["results"]] == [newer.pk, older.pk]
    first = body["results"][0]
    assert first["actor"]["username"] == newer.actor.username
    assert first["workout"] == {"id": workout.pk, "title": workout.title}
    assert first["is_read"] is False


def test_follow_notification_names_no_workout(signed_in_client: APIClient, user: User) -> None:
    """A Follow Notification concerns a User, so it names no Workout."""
    FollowManager.follow(UserFactory.create(), user)

    body = signed_in_client.get(reverse("interactions:notifications")).json()

    assert body["results"][0]["workout"] is None


def test_list_pages_twenty_at_a_time(signed_in_client: APIClient, user: User) -> None:
    """Notifications come 20 at a time."""
    NotificationFactory.create_batch(23, recipient=user)

    first = signed_in_client.get(reverse("interactions:notifications")).json()
    second = signed_in_client.get(first["next"]).json()

    assert len(first["results"]) == 20
    assert len(second["results"]) == 3


@pytest.mark.parametrize("viewer_is_blocker", [True, False])
def test_list_and_count_hide_users_across_a_block(
    signed_in_client: APIClient, user: User, viewer_is_blocker: bool
) -> None:
    """Notifications from a User on either side of a Block are hidden and not counted."""
    hidden = NotificationFactory.create(recipient=user)
    shown = NotificationFactory.create(recipient=user)
    if viewer_is_blocker:
        BlockManager.block(user, hidden.actor)
    else:
        BlockManager.block(hidden.actor, user)

    listed = signed_in_client.get(reverse("interactions:notifications")).json()
    count = signed_in_client.get(reverse("interactions:notifications-unread-count")).json()

    assert [item["id"] for item in listed["results"]] == [shown.pk]
    assert count == {"unread_count": 1}


def test_unread_count_counts_only_unread(signed_in_client: APIClient, user: User) -> None:
    """The bell's count is the viewer's unread Notifications."""
    # FR-INT-008
    NotificationFactory.create_batch(2, recipient=user)
    NotificationFactory.create(recipient=user, read=True)
    NotificationFactory.create()

    response = signed_in_client.get(reverse("interactions:notifications-unread-count"))

    assert response.json() == {"unread_count": 2}


def test_mark_read_up_to_the_newest_seen(signed_in_client: APIClient, user: User) -> None:
    """Opening the list marks read what it showed, but not one that arrived after."""
    # FR-INT-008
    seen = NotificationFactory.create_batch(2, recipient=user)
    arrived_later = NotificationFactory.create(recipient=user)
    others = NotificationFactory.create()

    response = signed_in_client.post(
        reverse("interactions:notifications-mark-read"),
        {"up_to": seen[-1].pk},
        format="json",
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT
    unread = set(Notification.objects.filter(read_at__isnull=True).values_list("pk", flat=True))
    assert unread == {arrived_later.pk, others.pk}
