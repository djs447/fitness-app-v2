from collections.abc import Mapping
from datetime import datetime
from typing import Any

from django.utils import timezone

from accounts.models import User
from workouts.activity_types import METRICS, ActivityType, get_activity_type
from workouts.constants import ProcessingStatus, WorkoutSource
from workouts.models import Workout
from workouts.utils.time_zones import local_to_utc, weekday_in


class ManualEntryManager:
    """The rules for a Workout typed in by its owner (FR-WKT-010, FR-WKT-021, FR-WKT-024).

    Every field of a Manual Entry is editable, so creating and editing run the
    same checks over the Workout's complete set of values.
    """

    @classmethod
    def errors(cls, values: Mapping[str, Any]) -> dict[str, str]:
        """Check a complete set of Manual Entry values against their Activity Type.

        Args:
            values: Every field the Workout would end up with, including
                activity_type, other_label, indoor, start_local and time_zone, and
                each Metric key.

        Returns:
            A message for each field that breaks a rule; empty when all is well.
        """
        activity_type = get_activity_type(values["activity_type"])
        errors = cls._metric_errors(activity_type, bool(values.get("indoor")), values)
        if values.get("other_label") and not activity_type.takes_label:
            errors["other_label"] = f"A {activity_type.label} takes no label."
        start_time = local_to_utc(values["start_local"], values["time_zone"])
        if start_time > timezone.now():
            errors["start_local"] = "A Workout cannot start in the future."
        return errors

    @classmethod
    def create(cls, owner: User, values: Mapping[str, Any]) -> Workout:
        """Save a new Manual Entry, Ready at once.

        Args:
            owner: The User entering it.
            values: Values that have passed errors(). Visibility falls back to the
                owner's Default Visibility (FR-SOC-005).

        Returns:
            The saved Workout.
        """
        workout = Workout(
            owner=owner,
            source=WorkoutSource.MANUAL_ENTRY,
            processing_status=ProcessingStatus.READY,
            visibility=owner.default_visibility,
        )
        return cls._save(workout, values)

    @classmethod
    def update(cls, workout: Workout, values: Mapping[str, Any]) -> Workout:
        """Save changed fields of an existing Manual Entry.

        Args:
            workout: The Workout to change.
            values: The changed fields, which together with the rest have passed errors().

        Returns:
            The saved Workout.
        """
        return cls._save(workout, values)

    @classmethod
    def current_values(cls, workout: Workout) -> dict[str, Any]:
        """Read the values errors() checks from a saved Workout.

        Args:
            workout: A Ready Manual Entry.

        Returns:
            Its values, keyed as errors() expects, ready to merge with changes.
        """
        return {
            "activity_type": workout.activity_type,
            "other_label": workout.other_label,
            "indoor": workout.indoor,
            "start_local": workout.start_local,
            "time_zone": workout.time_zone,
            "distance": workout.distance,
            "elevation_gain": workout.elevation_gain,
            "average_heart_rate": workout.average_heart_rate,
        }

    @classmethod
    def default_title(
        cls, activity_type: ActivityType, other_label: str, start_time: datetime, time_zone: str
    ) -> str:
        """Title a Workout from its local weekday and sport, e.g. "Saturday Run".

        Args:
            activity_type: The Workout's Activity Type.
            other_label: The owner's name for the sport, used instead of the type's
                title noun when the type takes a label and one is given.
            start_time: The Workout's start instant.
            time_zone: The Workout's zone, which decides the weekday.

        Returns:
            The default title (FR-WKT-021).
        """
        noun = (
            other_label if activity_type.takes_label and other_label else activity_type.title_noun
        )
        return f"{weekday_in(start_time, time_zone)} {noun}"

    @classmethod
    def _metric_errors(
        cls, activity_type: ActivityType, indoor: bool, values: Mapping[str, Any]
    ) -> dict[str, str]:
        # Every defined Metric is checked, so one the type does not take is refused
        # rather than stored where nothing would ever show it.
        errors: dict[str, str] = {}
        for metric in METRICS.values():
            if values.get(metric.key) is None:
                continue
            if not activity_type.takes_metric(metric.key):
                errors[metric.key] = f"A {activity_type.label} does not record {metric.label}."
            elif indoor and metric.hidden_when_indoor:
                errors[metric.key] = f"{metric.label} does not apply to an Indoor Workout."
        return errors

    @classmethod
    def _save(cls, workout: Workout, values: Mapping[str, Any]) -> Workout:
        fields = dict(values)
        start_local = fields.pop("start_local", None)
        for name, value in fields.items():
            setattr(workout, name, value)
        if start_local is not None:
            workout.start_time = local_to_utc(start_local, workout.time_zone)
        if workout.start_time is None:
            raise ValueError("A Manual Entry needs a start time; check it with errors() first.")
        # A Manual Entry is never kept untitled: an emptied title falls back to the default.
        if not workout.title:
            workout.title = cls.default_title(
                get_activity_type(workout.activity_type),
                workout.other_label,
                workout.start_time,
                workout.time_zone,
            )
        workout.save()
        return workout
