"""Models for Follow, Follow Request, Block, and the Visibility rules."""

from django.conf import settings
from django.db import models

from social.constants import FollowStatus


class Follow(models.Model):
    """A one-way link from a Follower to the User they follow (FR-SOC-001).

    While its status is Requested it is a Follow Request and grants no access;
    only an accepted Follow makes the follower one of the followed User's
    Followers (FR-SOC-003).
    """

    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="follows_made"
    )
    followed = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="follows_received"
    )
    status = models.CharField(max_length=16, choices=FollowStatus.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=("follower", "followed"),
                name="social_follow_once_per_pair",
                violation_error_message="That User is already followed.",
            ),
            models.CheckConstraint(
                condition=~models.Q(follower=models.F("followed")),
                name="social_follow_not_self",
                violation_error_message="A User cannot follow themself.",
            ),
        )
        indexes = (
            # The Followers menu lists a User's pending requests, newest first.
            models.Index(fields=("followed", "status", "-created_at"), name="social_follow_inbox"),
        )

    def __str__(self) -> str:
        """Name both Users and the status, for the admin.

        Returns:
            A short description of the Follow.
        """
        return f"{self.follower} → {self.followed} ({self.get_status_display()})"


class Block(models.Model):
    """A User's choice to cut off another User (FR-SOC-011, FR-SOC-012)."""

    blocker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blocks_made"
    )
    blocked = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blocks_received"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=("blocker", "blocked"),
                name="social_block_once_per_pair",
                violation_error_message="That User is already blocked.",
            ),
            models.CheckConstraint(
                condition=~models.Q(blocker=models.F("blocked")),
                name="social_block_not_self",
                violation_error_message="A User cannot block themself.",
            ),
        )

    def __str__(self) -> str:
        """Name both Users, for the admin.

        Returns:
            A short description of the Block.
        """
        return f"{self.blocker} blocks {self.blocked}"
