from django.db.models import Q, QuerySet

from accounts.models import User
from social.constants import FollowStatus, Visibility
from social.models import Block, Follow
from workouts.constants import ProcessingStatus
from workouts.managers.workouts import WorkoutQuerySet
from workouts.models import Workout


class WorkoutAccess:
    """Decides which Workouts a viewer may see (FR-SOC-007, FR-WKT-008, NFR-SEC-005).

    Every endpoint that returns a Workout, or anything attached to one, starts
    from visible_to(), so Visibility, Follow state, Block and Processing Status
    are combined here and nowhere else.
    """

    @classmethod
    def visible_to(cls, viewer: User) -> WorkoutQuerySet:
        """Return every Workout the viewer may see.

        The owner sees all of their own Workouts, unfinished ones included. Anyone
        else sees only Ready Workouts whose Visibility admits them: Everyone
        Workouts, and Followers Workouts of Users they follow with an accepted
        Follow. A Block in either direction hides all of the other User's Workouts.
        The rules are part of the query, so a lost Follow or a new Block applies
        to the very next request (FR-SOC-008).

        Args:
            viewer: The signed-in User asking.

        Returns:
            A queryset of the Workouts they may see.
        """
        own = Q(owner=viewer)
        admitted = Q(visibility=Visibility.EVERYONE) | Q(
            visibility=Visibility.FOLLOWERS, owner__in=cls.followed_by(viewer)
        )
        others = (
            Q(processing_status=ProcessingStatus.READY)
            & admitted
            & ~Q(owner__in=cls.blocked_either_way(viewer))
        )
        return Workout.objects.filter(own | others)

    @classmethod
    def followed_by(cls, viewer: User) -> QuerySet[Follow, int]:
        """Return the ids of the Users the viewer follows with an accepted Follow.

        A Follow Request still waiting grants nothing (FR-SOC-003).

        Args:
            viewer: The follower.

        Returns:
            A subquery of followed User ids.
        """
        return Follow.objects.filter(follower=viewer, status=FollowStatus.ACCEPTED).values_list(
            "followed", flat=True
        )

    @classmethod
    def blocked_either_way(cls, viewer: User) -> QuerySet[User]:
        """Return the Users the viewer has blocked or been blocked by (FR-SOC-012).

        Args:
            viewer: The signed-in User.

        Returns:
            A subquery of those Users.
        """
        return User.objects.filter(
            Q(pk__in=Block.objects.filter(blocker=viewer).values("blocked"))
            | Q(pk__in=Block.objects.filter(blocked=viewer).values("blocker"))
        )
