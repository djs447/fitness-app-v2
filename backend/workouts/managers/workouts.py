from typing import TYPE_CHECKING

from django.db import models

from workouts.constants import ProcessingStatus

if TYPE_CHECKING:
    # Ruff does not read the QuerySet["Workout"] string below as a use; mypy does.
    from workouts.models import Workout  # noqa: F401


class WorkoutQuerySet(models.QuerySet["Workout"]):
    """Shared Workout filters, so rules such as "only Ready is public" live in one place."""

    def ready(self) -> "WorkoutQuerySet":
        """Keep only Ready Workouts: the only ones anyone but their owner may see.

        Returns:
            The filtered queryset.
        """
        return self.filter(processing_status=ProcessingStatus.READY)

    def unfinished(self) -> "WorkoutQuerySet":
        """Keep only Processing and Failed Workouts: their owner's placeholders.

        Returns:
            The filtered queryset.
        """
        return self.exclude(processing_status=ProcessingStatus.READY)

    def newest_first(self) -> "WorkoutQuerySet":
        """Order by start time, newest first, with the id breaking ties.

        The same order as the keyset that pages My Workouts and the Feed, so a page
        never skips or repeats a Workout (FR-FEED-003, FR-FEED-004).

        Returns:
            The ordered queryset.
        """
        return self.order_by("-start_time", "-id")

    def with_owner(self) -> "WorkoutQuerySet":
        """Load each Workout's owner in the same query, for the Workout Card.

        Returns:
            The queryset, joined to its owners.
        """
        return self.select_related("owner")


WorkoutManager = models.Manager.from_queryset(WorkoutQuerySet)
