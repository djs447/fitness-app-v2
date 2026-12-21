from django.db.models import Q, QuerySet
from django.utils import timezone

from accounts.models import User
from interactions.constants import NotificationKind
from interactions.models import Comment, Like, Notification
from social.constants import FollowStatus
from social.managers.access import WorkoutAccess
from social.managers.blocks import BlockManager
from social.models import Follow
from workouts.models import Workout


class NotificationManager:
    """Creates, lists and marks read the Notifications of FR-INT-007 to FR-INT-009.

    Notifications are made inside the request that causes them (CLAUDE.md).
    Each points at its cause, so undoing a Like, Comment or Follow deletes
    its Notification through the foreign key.
    """

    @classmethod
    def follow_made(cls, follow: Follow) -> None:
        """Tell the followed User about a new Follow or Follow Request.

        Args:
            follow: The Follow just created.
        """
        kind = (
            NotificationKind.FOLLOW_REQUEST
            if follow.status == FollowStatus.REQUESTED
            else NotificationKind.FOLLOW
        )
        cls.notify(follow.followed, follow.follower, kind, follow=follow)

    @classmethod
    def requests_answered(cls, follows: QuerySet[Follow]) -> None:
        """Remove the Follow Request Notifications of requests now answered.

        A declined request is deleted and takes its Notification with it; an
        accepted one stays as a Follow, so its request Notification goes here.

        Args:
            follows: The Follows whose requests were answered.
        """
        Notification.objects.filter(
            follow__in=follows, kind=NotificationKind.FOLLOW_REQUEST
        ).delete()

    @classmethod
    def like_made(cls, like: Like) -> None:
        """Tell a Workout's owner about a new Like.

        Args:
            like: The Like just created, with its Workout loaded.
        """
        cls.notify(
            like.workout.owner, like.user, NotificationKind.LIKE, workout=like.workout, like=like
        )

    @classmethod
    def comment_made(cls, comment: Comment) -> None:
        """Tell a Workout's owner about a new Comment.

        Args:
            comment: The Comment just created, with its Workout loaded.
        """
        cls.notify(
            comment.workout.owner,
            comment.author,
            NotificationKind.COMMENT,
            workout=comment.workout,
            comment=comment,
        )

    @classmethod
    def notify(
        cls,
        recipient: User,
        actor: User,
        kind: NotificationKind,
        *,
        workout: Workout | None = None,
        like: Like | None = None,
        comment: Comment | None = None,
        follow: Follow | None = None,
    ) -> None:
        """Create one Notification, unless the rules say there should be none.

        No one is notified of their own actions, nor of actions by a User on
        either side of a Block with them (FR-INT-009).

        Args:
            recipient: The User to tell.
            actor: The User who acted.
            kind: What they did.
            workout: The Workout concerned, for a Like or Comment.
            like: The Like that caused it.
            comment: The Comment that caused it.
            follow: The Follow that caused it.
        """
        if recipient.pk == actor.pk or BlockManager.exists_between(recipient, actor):
            return
        Notification.objects.create(
            recipient=recipient,
            actor=actor,
            kind=kind,
            workout=workout,
            like=like,
            comment=comment,
            follow=follow,
        )

    @classmethod
    def for_recipient(cls, recipient: User) -> QuerySet[Notification]:
        """Return the Notifications a User may see, newest first.

        Notifications from Users on either side of a Block are hidden, so a
        Block made later hides earlier ones too.

        Args:
            recipient: The signed-in User.

        Returns:
            Their Notifications, with actor and Workout loaded.
        """
        return (
            Notification.objects.filter(recipient=recipient)
            .exclude(actor__in=WorkoutAccess.blocked_either_way(recipient))
            .select_related("actor", "workout")
        )

    @classmethod
    def unread_count(cls, recipient: User) -> int:
        """Count the User's unread Notifications, for the bell (FR-INT-008).

        Args:
            recipient: The signed-in User.

        Returns:
            How many they have not yet seen.
        """
        return cls.for_recipient(recipient).filter(read_at__isnull=True).count()

    @classmethod
    def mark_read(cls, recipient: User, up_to: int) -> None:
        """Mark read the Notifications the User has been shown.

        Only those up to the newest one shown are marked, so one arriving while
        the list was open stays unread.

        Args:
            recipient: The signed-in User.
            up_to: The id of the newest Notification they were shown.
        """
        Notification.objects.filter(
            Q(recipient=recipient, read_at__isnull=True, pk__lte=up_to)
        ).update(read_at=timezone.now())
