"""Models for Like, Comment and Notification."""

from django.conf import settings
from django.db import models

from interactions.constants import COMMENT_MAX_LENGTH, NotificationKind


class Like(models.Model):
    """A signed-in User's single mark of approval on a Workout (FR-INT-001)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes"
    )
    workout = models.ForeignKey("workouts.Workout", on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=("user", "workout"),
                name="interactions_like_once_per_workout",
                violation_error_message="That Workout is already Liked.",
            ),
        )
        indexes = (
            # The likers list pages a Workout's Likes, newest first.
            models.Index(fields=("workout", "-created_at"), name="interactions_like_order"),
        )

    def __str__(self) -> str:
        """Name the User and the Workout, for the admin.

        Returns:
            A short description of the Like.
        """
        return f"{self.user} likes {self.workout}"


class Comment(models.Model):
    """A text reply by a User on a Workout (FR-INT-003). Comments cannot be edited."""

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments"
    )
    workout = models.ForeignKey(
        "workouts.Workout", on_delete=models.CASCADE, related_name="comments"
    )
    body = models.TextField(max_length=COMMENT_MAX_LENGTH)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = (
            # Comments are read oldest first, and a Workout Card reads the latest.
            models.Index(fields=("workout", "created_at"), name="interactions_comment_order"),
        )

    def __str__(self) -> str:
        """Name the author and the Workout, for the admin.

        Returns:
            A short description of the Comment.
        """
        return f"{self.author} on {self.workout}"


class Notification(models.Model):
    """An in-app message telling a User what someone did (FR-INT-007).

    Each Notification points at the Like, Comment or Follow that caused it,
    so undoing that action deletes the Notification with it. read_at stays
    empty until the recipient opens their Notifications (FR-INT-008).
    """

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications_caused"
    )
    kind = models.CharField(max_length=16, choices=NotificationKind.choices)
    # The Workout a Like or Comment Notification concerns; empty for Follows.
    workout = models.ForeignKey(
        "workouts.Workout",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    like = models.ForeignKey(
        Like, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    comment = models.ForeignKey(
        Comment, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    follow = models.ForeignKey(
        "social.Follow",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField("read at", null=True, blank=True)

    class Meta:
        indexes = (
            # The bell lists a User's Notifications newest first and counts the unread.
            models.Index(fields=("recipient", "-created_at"), name="interactions_notif_inbox"),
        )

    def __str__(self) -> str:
        """Name the actor, the kind and the recipient, for the admin.

        Returns:
            A short description of the Notification.
        """
        return f"{self.get_kind_display()} by {self.actor} for {self.recipient}"
