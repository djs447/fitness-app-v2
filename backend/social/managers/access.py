from django.db.models import Count, Exists, IntegerField, OuterRef, Q, QuerySet, Subquery
from django.db.models.functions import Coalesce

from accounts.models import User
from interactions.models import Comment, Like
from social.constants import FollowStatus, Visibility
from social.models import Block, Follow
from workouts.constants import ProcessingStatus
from workouts.managers.workouts import WorkoutQuerySet
from workouts.models import MetricSeries, Route, Workout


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


class InteractionAccess:
    """Decides which Workouts take Likes and Comments, and which of them a viewer sees.

    Only a Ready Workout the viewer may see takes Likes and Comments
    (FR-INT-001, FR-INT-003, FR-WKT-008). Likes and Comments by Users on either
    side of a Block with the viewer are hidden from them and left out of every
    count, so a count always matches the list it opens (FR-INT-002).
    """

    @classmethod
    def workouts_open_to(cls, viewer: User) -> WorkoutQuerySet:
        """Return the Workouts the viewer may Like, Comment on, or read those of.

        Args:
            viewer: The signed-in User.

        Returns:
            The Ready Workouts the viewer may see.
        """
        return WorkoutAccess.visible_to(viewer).ready()

    @classmethod
    def likes_seen_by(cls, viewer: User) -> QuerySet[Like]:
        """Return the Likes the viewer may see, on any Workout open to them.

        Args:
            viewer: The signed-in User.

        Returns:
            The Likes, leaving out any by a User across a Block.
        """
        return Like.objects.filter(workout__in=cls.workouts_open_to(viewer)).exclude(
            user__in=WorkoutAccess.blocked_either_way(viewer)
        )

    @classmethod
    def comments_seen_by(cls, viewer: User) -> QuerySet[Comment]:
        """Return the Comments the viewer may see, on any Workout open to them.

        Args:
            viewer: The signed-in User.

        Returns:
            The Comments, leaving out any by a User across a Block.
        """
        return Comment.objects.filter(workout__in=cls.workouts_open_to(viewer)).exclude(
            author__in=WorkoutAccess.blocked_either_way(viewer)
        )

    @classmethod
    def with_counts(cls, workouts: WorkoutQuerySet, viewer: User) -> WorkoutQuerySet:
        """Annotate each Workout with like_count, comment_count and viewer_has_liked.

        Each count is one correlated subquery, so a page of Workouts stays one
        query and no join multiplies rows.

        Args:
            workouts: The Workouts to annotate.
            viewer: The signed-in User.

        Returns:
            The same Workouts with the three annotations.
        """
        blocked = WorkoutAccess.blocked_either_way(viewer)
        likes = Like.objects.filter(workout=OuterRef("pk")).exclude(user__in=blocked)
        comments = Comment.objects.filter(workout=OuterRef("pk")).exclude(author__in=blocked)
        return workouts.annotate(
            like_count=cls.count_of(likes),
            comment_count=cls.count_of(comments),
            viewer_has_liked=Exists(Like.objects.filter(workout=OuterRef("pk"), user=viewer)),
        )

    @classmethod
    def count_of(cls, rows: QuerySet[Like] | QuerySet[Comment]) -> Coalesce:
        """Turn a queryset correlated on its Workout into a count for annotation.

        Args:
            rows: Likes or Comments filtered by workout=OuterRef("pk").

        Returns:
            An expression counting them, zero when there are none.
        """
        counted = rows.order_by().values("workout").annotate(total=Count("pk")).values("total")
        return Coalesce(Subquery(counted, output_field=IntegerField()), 0)


class RouteAccess:
    """Decides who sees a Workout's Route and its Metric series (FR-SOC-007, FR-WKT-025).

    A Route goes with its Workout's access, and further only to the owner once
    they hide it. Metric series go with the Workout's access alone.
    """

    @classmethod
    def routes_seen_by(cls, viewer: User) -> QuerySet[Route]:
        """Return the Routes the viewer may see.

        Args:
            viewer: The signed-in User.

        Returns:
            Routes of Ready Workouts the viewer may see, leaving out hidden ones
            unless the viewer owns them.
        """
        return Route.objects.filter(workout__in=WorkoutAccess.visible_to(viewer).ready()).filter(
            cls._shown_to(viewer, "workout__")
        )

    @classmethod
    def series_seen_by(cls, viewer: User) -> QuerySet[MetricSeries]:
        """Return the Metric series the viewer may see.

        Args:
            viewer: The signed-in User.

        Returns:
            Series of Ready Workouts the viewer may see.
        """
        return MetricSeries.objects.filter(workout__in=WorkoutAccess.visible_to(viewer).ready())

    @classmethod
    def with_route_flag(cls, workouts: WorkoutQuerySet, viewer: User) -> WorkoutQuerySet:
        """Annotate each Workout with has_route: whether the viewer is shown its Route.

        Args:
            workouts: Workouts the viewer may already see.
            viewer: The signed-in User.

        Returns:
            The same Workouts with the has_route annotation.
        """
        shown = Route.objects.filter(workout=OuterRef("pk")).filter(
            cls._shown_to(viewer, "workout__")
        )
        return workouts.annotate(has_route=Exists(shown))

    @classmethod
    def _shown_to(cls, viewer: User, prefix: str) -> Q:
        # The owner always sees their Route; others only while it is not hidden.
        return Q(**{f"{prefix}owner": viewer}) | Q(**{f"{prefix}hide_route": False})
