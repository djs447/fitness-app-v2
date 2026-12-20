"""Reusable domain strings and enums for this app, named with CONTEXT.md terms.

Individual Activity Types are not constants here: they are definitions in
`workouts.activity_types`, and code reads their attributes (FR-MET-002).
"""

from django.db import models

# A Workout's title, and the Other label that can stand in for its Activity Type.
TITLE_MAX_LENGTH = 100
OTHER_LABEL_MAX_LENGTH = 40
DESCRIPTION_MAX_LENGTH = 2000
LOCATION_MAX_LENGTH = 100
EQUIPMENT_MAX_LENGTH = 100

# Workouts per page of My Workouts and the Feed (FR-FEED-004).
WORKOUT_PAGE_SIZE = 20


class WorkoutSource(models.TextChoices):
    """How a Workout was created."""

    FIT_UPLOAD = "fit_upload", "FIT Upload"
    MANUAL_ENTRY = "manual_entry", "Manual Entry"


class ProcessingStatus(models.TextChoices):
    """How far a Workout's file has been read. Every Manual Entry is Ready."""

    PROCESSING = "processing", "Processing"
    READY = "ready", "Ready"
    FAILED = "failed", "Failed"


class MetricKind(models.TextChoices):
    """What a Metric measures, which decides its storage and display units."""

    # Stored in metres; shown in km, mi, m or yd.
    LENGTH = "length", "Length"
    # Stored in metres; shown in m or ft.
    ELEVATION = "elevation", "Elevation"
    # Stored and shown in beats per minute.
    HEART_RATE = "heart_rate", "Heart rate"


class LengthUnit(models.TextChoices):
    """A unit a distance can be entered or shown in."""

    METRE = "m", "m"
    KILOMETRE = "km", "km"
    YARD = "yd", "yd"
    MILE = "mi", "mi"


class SpeedDisplay(models.TextChoices):
    """Whether an Activity Type shows pace (time per distance) or speed."""

    PACE = "pace", "Pace"
    SPEED = "speed", "Speed"
