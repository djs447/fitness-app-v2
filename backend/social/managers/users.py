from django.db.models import CharField, Exists, OuterRef, Q, QuerySet, Value
from django.db.models.expressions import Case, When
from django.db.models.functions import Lower

from accounts.models import User
from social.constants import FollowState, FollowStatus
from social.models import Block, Follow


class UserDirectory:
    """Decides which other Users a viewer can find, follow or block (FR-SOC-009, FR-SOC-012).

    Each queryset carries follow_state, the viewer's standing toward each User,
    so a Follow button never needs a query of its own (FR-SOC-010).
    """

    @classmethod
    def findable_by(cls, viewer: User) -> QuerySet[User]:
        """Return the Users the viewer may find, see a summary of, and Follow.

        Leaves out the viewer, inactive accounts, and anyone who has blocked the
        viewer, so a blocker is indistinguishable from a User who does not exist.

        Args:
            viewer: The signed-in User.

        Returns:
            The Users, each annotated with follow_state.
        """
        return cls.blockable_by(viewer).exclude(
            Exists(Block.objects.filter(blocker=OuterRef("pk"), blocked=viewer))
        )

    @classmethod
    def blockable_by(cls, viewer: User) -> QuerySet[User]:
        """Return the Users the viewer may Block or unblock.

        A User who blocked the viewer can still be blocked back, so only the viewer
        and inactive accounts are left out.

        Args:
            viewer: The signed-in User.

        Returns:
            The Users, each annotated with follow_state.
        """
        return cls.with_follow_state(
            User.objects.filter(is_active=True).exclude(pk=viewer.pk), viewer
        )

    @classmethod
    def search(cls, viewer: User, text: str) -> QuerySet[User]:
        """Find Users by part of their Username or display name, ignoring case.

        Args:
            viewer: The signed-in User searching.
            text: The search text, already checked for length.

        Returns:
            The matching findable Users, annotated with username_key for ordering.
        """
        return (
            cls.findable_by(viewer)
            .filter(Q(username__icontains=text) | Q(display_name__icontains=text))
            .annotate(username_key=Lower("username"))
        )

    @classmethod
    def blocked_by(cls, viewer: User) -> QuerySet[User]:
        """Return the Users the viewer has blocked, by Username (FR-SOC-013).

        Args:
            viewer: The blocker.

        Returns:
            The blocked Users, annotated with follow_state.
        """
        return (
            cls.blockable_by(viewer)
            .filter(Exists(Block.objects.filter(blocker=viewer, blocked=OuterRef("pk"))))
            .order_by(Lower("username"))
        )

    @classmethod
    def with_follow_state(cls, users: QuerySet[User], viewer: User) -> QuerySet[User]:
        """Annotate each User with how the viewer stands toward them.

        A Block made by the viewer outranks everything, since it removed any
        Follow; then an accepted Follow; then a request still waiting.

        Args:
            users: The Users to annotate.
            viewer: The signed-in User.

        Returns:
            The same Users with a follow_state of FollowState values.
        """
        follows = Follow.objects.filter(follower=viewer, followed=OuterRef("pk"))
        return users.annotate(
            follow_state=Case(
                When(
                    Exists(Block.objects.filter(blocker=viewer, blocked=OuterRef("pk"))),
                    then=Value(FollowState.BLOCKED.value),
                ),
                When(
                    Exists(follows.filter(status=FollowStatus.ACCEPTED)),
                    then=Value(FollowState.FOLLOWING.value),
                ),
                When(
                    Exists(follows.filter(status=FollowStatus.REQUESTED)),
                    then=Value(FollowState.REQUESTED.value),
                ),
                default=Value(FollowState.NOT_FOLLOWING.value),
                output_field=CharField(),
            )
        )
