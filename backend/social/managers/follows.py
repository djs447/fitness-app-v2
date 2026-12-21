from django.db import models, transaction

from accounts.models import User
from interactions.managers.notifications import NotificationManager
from social.constants import FollowStatus
from social.exceptions import FollowRefusedError
from social.managers.blocks import BlockManager
from social.models import Follow


class FollowManager:
    """The rules for Follows and Follow Requests (FR-SOC-001 to FR-SOC-004)."""

    @classmethod
    def follow(cls, follower: User, followed: User) -> Follow:
        """Follow a User, or ask to when they approve their Followers.

        Following someone already followed, or already asked, changes nothing.

        Args:
            follower: The User following.
            followed: The User to follow.

        Returns:
            The Follow: Accepted at once, or Requested while the followed User has
            Approve Followers on (FR-SOC-002, FR-SOC-003).

        Raises:
            FollowRefusedError: If a User tries to follow themself, or a Block
                stands between the two in either direction (FR-SOC-012).
        """
        if follower.pk == followed.pk:
            raise FollowRefusedError("A User cannot follow themself.")
        if BlockManager.exists_between(follower, followed):
            raise FollowRefusedError("A Block stands between these Users.")
        status = FollowStatus.REQUESTED if followed.approve_followers else FollowStatus.ACCEPTED
        follow, created = Follow.objects.get_or_create(
            follower=follower, followed=followed, defaults={"status": status}
        )
        # A repeated Follow changes nothing, so it tells no one again.
        if created:
            NotificationManager.follow_made(follow)
        return follow

    @classmethod
    def unfollow(cls, follower: User, followed: User) -> None:
        """Stop following a User, or withdraw a Follow Request still waiting.

        Args:
            follower: The User who follows, or asked to.
            followed: The User they follow.
        """
        Follow.objects.filter(follower=follower, followed=followed).delete()

    @classmethod
    def remove_follower(cls, followed: User, follower: User) -> None:
        """Remove someone who follows this User (FR-SOC-004).

        Args:
            followed: The User removing a Follower.
            follower: The Follower to remove.
        """
        Follow.objects.filter(follower=follower, followed=followed).delete()

    @classmethod
    def pending_requests_for(cls, followed: User) -> models.QuerySet[Follow]:
        """List the Follow Requests waiting for a User's answer, newest first.

        Args:
            followed: The User asked.

        Returns:
            The Requested Follows, with each follower loaded.
        """
        return (
            Follow.objects.filter(followed=followed, status=FollowStatus.REQUESTED)
            .select_related("follower")
            .order_by("-created_at", "-id")
        )

    @classmethod
    def accept(cls, followed: User, request_id: int) -> Follow:
        """Accept one of a User's Follow Requests, making the requester a Follower.

        Args:
            followed: The User answering.
            request_id: The Follow Request's id.

        Returns:
            The now accepted Follow.

        Raises:
            Follow.DoesNotExist: If no such request is waiting for this User.
        """
        follow = cls.pending_requests_for(followed).get(pk=request_id)
        with transaction.atomic():
            follow.status = FollowStatus.ACCEPTED
            follow.save(update_fields=["status"])
            NotificationManager.requests_answered(Follow.objects.filter(pk=follow.pk))
        return follow

    @classmethod
    def decline(cls, followed: User, request_id: int) -> None:
        """Decline one of a User's Follow Requests, removing it.

        Args:
            followed: The User answering.
            request_id: The Follow Request's id.

        Raises:
            Follow.DoesNotExist: If no such request is waiting for this User.
        """
        cls.pending_requests_for(followed).get(pk=request_id).delete()

    @classmethod
    def set_approve_followers(cls, user: User, *, enabled: bool) -> None:
        """Turn Approve Followers on or off.

        Turning it off means anyone may follow at once, so every request still
        waiting is accepted. Turning it on leaves existing Followers as they are.

        Args:
            user: The User changing the setting.
            enabled: Whether new Follows should wait for approval.
        """
        with transaction.atomic():
            user.approve_followers = enabled
            user.save(update_fields=["approve_followers"])
            if not enabled:
                pending = Follow.objects.filter(followed=user, status=FollowStatus.REQUESTED)
                NotificationManager.requests_answered(pending)
                pending.update(status=FollowStatus.ACCEPTED)
