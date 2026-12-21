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

# FR-WKT-006: the largest .FIT file accepted.
FIT_MAX_BYTES = 25 * 1024 * 1024
FAILURE_REASON_MAX_LENGTH = 200
DEVICE_ID_MAX_LENGTH = 100
# FR-WKT-009: how long a Failed Workout is kept before the daily job deletes it.
FAILED_WORKOUT_RETENTION_DAYS = 30
# The FIT sub sports recorded indoors: a treadmill, trainer or virtual course.
FIT_INDOOR_SUB_SPORTS = frozenset(
    {
        "treadmill",
        "indoor_cycling",
        "indoor_running",
        "indoor_walking",
        "indoor_rowing",
        "virtual_activity",
    }
)
# The FIT sport that names no particular sport, so it gives Other no label.
FIT_GENERIC_SPORT = "generic"


class UploadRejection(models.TextChoices):
    """Why a file was refused at upload, before any Workout exists (FR-WKT-006)."""

    NOT_FIT = "not_fit", "That is not a .FIT file."
    TOO_LARGE = "too_large", "That file is larger than 25 MB."


class FailureReason(models.TextChoices):
    """Why an accepted file could not become a Ready Workout (FR-WKT-004, FR-WKT-005)."""

    UNREADABLE = "unreadable", "This file could not be read as an activity."
    MULTISPORT = "multisport", "Multisport files are not supported yet."
    DUPLICATE = "duplicate", "You have already uploaded this Workout."
    NO_DURATION = "no_duration", "This file records no time."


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
    # Stored and shown per minute, in the unit the Activity Type names, e.g. steps.
    CADENCE = "cadence", "Cadence"
    # Stored in metres per second; shown as pace or speed, as the Activity Type does.
    SPEED = "speed", "Speed"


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


# FR-WKT-002: the most points a stored Route, and each stored series, keeps.
MAX_TRACK_POINTS = 1000
# The Route thumbnail's size on a Workout Card, in CSS pixels (FR-FEED-005).
THUMBNAIL_WIDTH = 320
THUMBNAIL_HEIGHT = 160
