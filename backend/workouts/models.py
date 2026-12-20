"""Models for Workout, Activity Type, FIT parsing, Route, Metrics and the Feed."""

from datetime import datetime
from typing import ClassVar
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import models

from social.constants import Visibility
from workouts.activity_types import activity_type_choices
from workouts.constants import (
    DESCRIPTION_MAX_LENGTH,
    EQUIPMENT_MAX_LENGTH,
    LOCATION_MAX_LENGTH,
    OTHER_LABEL_MAX_LENGTH,
    TITLE_MAX_LENGTH,
    ProcessingStatus,
    WorkoutSource,
)
from workouts.managers.workouts import WorkoutManager, WorkoutQuerySet


class Workout(models.Model):
    """One recorded session of a single Activity Type, owned by one User.

    Measurements are stored in SI units: seconds, metres and beats per minute
    (C-006). Which Metrics apply is decided by the Activity Type definition.
    """

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workouts"
    )
    # Empty only while a FIT Upload is Processing; its file decides the type.
    activity_type = models.CharField(
        "Activity Type", max_length=32, choices=activity_type_choices, blank=True
    )
    # The owner's name for the sport, for Activity Types that take one (e.g. "Hike").
    other_label = models.CharField("label", max_length=OTHER_LABEL_MAX_LENGTH, blank=True)
    title = models.CharField(max_length=TITLE_MAX_LENGTH, blank=True)
    description = models.TextField(max_length=DESCRIPTION_MAX_LENGTH, blank=True)
    # A UTC instant; shown in time_zone (FR-WKT-021, FR-MET-008).
    start_time = models.DateTimeField(null=True, blank=True)
    time_zone = models.CharField("time zone", max_length=64, blank=True)
    duration = models.PositiveIntegerField("duration (s)", null=True, blank=True)
    distance = models.FloatField("distance (m)", null=True, blank=True)
    elevation_gain = models.FloatField("Elevation Gain (m)", null=True, blank=True)
    average_heart_rate = models.PositiveSmallIntegerField(
        "average heart rate (bpm)", null=True, blank=True
    )
    indoor = models.BooleanField(default=False)
    visibility = models.CharField(max_length=16, choices=Visibility.choices)
    allow_comments = models.BooleanField("allow comments", default=True)
    # Typed by the owner; reverse-geocoding a Route's start is a future decision.
    location = models.CharField(max_length=LOCATION_MAX_LENGTH, blank=True)
    # The device that recorded a FIT Upload. Empty for Manual Entries.
    equipment = models.CharField(max_length=EQUIPMENT_MAX_LENGTH, blank=True)
    source = models.CharField(max_length=16, choices=WorkoutSource.choices)
    processing_status = models.CharField(
        "Processing Status",
        max_length=16,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.READY,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects: ClassVar[WorkoutQuerySet] = WorkoutManager()  # type: ignore[assignment]  # django-stubs types from_queryset managers as the manager, which has the queryset's methods

    class Meta:
        indexes = (
            # My Workouts and the Feed page by start time then id (FR-FEED-004).
            models.Index(
                "owner",
                models.F("start_time").desc(),
                models.F("id").desc(),
                name="workouts_owner_newest_idx",
            ),
            models.Index(
                models.F("start_time").desc(),
                models.F("id").desc(),
                name="workouts_newest_idx",
            ),
        )
        constraints = (
            # A Ready Workout is complete: only an unread file lacks these.
            models.CheckConstraint(
                condition=~models.Q(processing_status=ProcessingStatus.READY)
                | (
                    models.Q(start_time__isnull=False, duration__isnull=False)
                    & ~models.Q(activity_type="")
                    & ~models.Q(time_zone="")
                ),
                name="workouts_workout_ready_is_complete",
                violation_error_message=(
                    "A Ready Workout needs an Activity Type, start time, time zone and duration."
                ),
            ),
            models.CheckConstraint(
                condition=models.Q(duration__isnull=True) | models.Q(duration__gt=0),
                name="workouts_workout_duration_positive",
                violation_error_message="A Workout lasts at least one second.",
            ),
            models.CheckConstraint(
                condition=models.Q(distance__isnull=True) | models.Q(distance__gte=0),
                name="workouts_workout_distance_not_negative",
                violation_error_message="Distance cannot be negative.",
            ),
            models.CheckConstraint(
                condition=models.Q(elevation_gain__isnull=True) | models.Q(elevation_gain__gte=0),
                name="workouts_workout_elevation_gain_not_negative",
                violation_error_message="Elevation Gain cannot be negative.",
            ),
        )

    def __str__(self) -> str:
        return self.title or f"Workout {self.pk}"

    @property
    def start_local(self) -> datetime | None:
        """The start as wall-clock time in the Workout's own time zone.

        Returns:
            A naive datetime, or None while a FIT Upload is Processing.
        """
        if self.start_time is None or not self.time_zone:
            return None
        return self.start_time.astimezone(ZoneInfo(self.time_zone)).replace(tzinfo=None)
