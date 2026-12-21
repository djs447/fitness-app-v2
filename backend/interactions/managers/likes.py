from accounts.models import User
from interactions.models import Like
from workouts.models import Workout


class LikeManager:
    """The rules for Liking a Workout (FR-INT-001).

    Callers pass a Workout already found among those open to the User, so the
    access rules are applied before anything here runs.
    """

    @classmethod
    def like(cls, user: User, workout: Workout) -> None:
        """Like a Workout. Liking it again changes nothing.

        Args:
            user: The User Liking it.
            workout: A Workout open to them.
        """
        Like.objects.get_or_create(user=user, workout=workout)

    @classmethod
    def unlike(cls, user: User, workout: Workout) -> None:
        """Remove the User's Like from a Workout, if there is one.

        Args:
            user: The User who Liked it.
            workout: The Workout.
        """
        Like.objects.filter(user=user, workout=workout).delete()
