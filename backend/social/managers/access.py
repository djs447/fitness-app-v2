from django.db.models import Q

from accounts.models import User
from social.constants import Visibility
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
        else sees only Ready Workouts whose Visibility admits them. Follow and
        Block are not modelled yet, so a Followers Workout is, for now, seen by its
        owner alone; that widens to accepted Followers once Follows exist.

        Args:
            viewer: The signed-in User asking.

        Returns:
            A queryset of the Workouts they may see.
        """
        own = Q(owner=viewer)
        public = Q(processing_status=ProcessingStatus.READY, visibility=Visibility.EVERYONE)
        return Workout.objects.filter(own | public)
