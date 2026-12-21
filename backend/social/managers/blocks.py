from django.db import transaction
from django.db.models import Q

from accounts.models import User
from social.exceptions import FollowRefusedError
from social.models import Block, Follow


class BlockManager:
    """The rules for blocking and unblocking another User (FR-SOC-011 to FR-SOC-013)."""

    @classmethod
    def block(cls, blocker: User, blocked: User) -> Block:
        """Block a User, removing every Follow and Follow Request between the two.

        Blocking someone already blocked changes nothing.

        Args:
            blocker: The User blocking.
            blocked: The User being blocked.

        Returns:
            The Block.

        Raises:
            FollowRefusedError: If a User tries to block themself.
        """
        if blocker.pk == blocked.pk:
            raise FollowRefusedError("A User cannot block themself.")
        # One transaction, so no Follow survives next to the new Block.
        with transaction.atomic():
            Follow.objects.filter(cls.pair(blocker, blocked, "follower", "followed")).delete()
            block, _ = Block.objects.get_or_create(blocker=blocker, blocked=blocked)
        return block

    @classmethod
    def unblock(cls, blocker: User, blocked: User) -> None:
        """Remove a Block. Earlier Follows are not restored (FR-SOC-013).

        Args:
            blocker: The User who made the Block.
            blocked: The User they blocked.
        """
        Block.objects.filter(blocker=blocker, blocked=blocked).delete()

    @classmethod
    def exists_between(cls, first: User, second: User) -> bool:
        """Say whether either User has blocked the other.

        Args:
            first: One User.
            second: The other User.

        Returns:
            True if a Block stands in either direction.
        """
        return Block.objects.filter(cls.pair(first, second, "blocker", "blocked")).exists()

    @classmethod
    def pair(cls, first: User, second: User, from_field: str, to_field: str) -> Q:
        """Build a filter matching rows that link two Users in either direction.

        Args:
            first: One User.
            second: The other User.
            from_field: The field naming the User who acts (follower or blocker).
            to_field: The field naming the User acted on (followed or blocked).

        Returns:
            A Q matching first → second and second → first.
        """
        return Q(**{from_field: first, to_field: second}) | Q(
            **{from_field: second, to_field: first}
        )
