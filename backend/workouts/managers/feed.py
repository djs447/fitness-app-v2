from accounts.models import User
from social.managers.access import WorkoutAccess
from workouts.managers.workouts import WorkoutQuerySet


class FeedManager:
    """Decides which Workouts make up a viewer's Feed (FR-FEED-002)."""

    @classmethod
    def workouts_for(cls, viewer: User) -> WorkoutQuerySet:
        """Return the Workouts in the viewer's Feed, unordered.

        The Feed holds the viewer's own Workouts and those of every User they
        follow, cut down by the shared access rules so Visibility, Block and
        Processing Status are never decided here. Only Ready Workouts appear:
        the viewer's own Processing and Failed placeholders stay in My Workouts.
        Follow is not modelled yet, so for now the viewer is the only author.

        Args:
            viewer: The signed-in User whose Feed this is.

        Returns:
            A queryset of the Feed's Workouts, joined to their owners.
        """
        # Widens to the viewer plus the Users they follow once Follow exists.
        authors = [viewer]
        return WorkoutAccess.visible_to(viewer).ready().filter(owner__in=authors).with_owner()
