"""The Activity Type definitions: the one place each sport's rules live (FR-MET-002).

A Metric is defined once, with what it measures and how it behaves. Each Activity
Type lists the Metrics it takes, so turning a Metric on or off for a sport means
editing that sport's list, never adding a flag or branching on the sport's name.
Adding a sport means adding one ActivityType to ACTIVITY_TYPES.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from accounts.constants import UnitSystem
from workouts.constants import LengthUnit, MetricKind, SpeedDisplay


@dataclass(frozen=True)
class Metric:
    """A measured quantity a Workout can record.

    Attributes:
        key: The Workout field and API field that holds the value.
        label: The name shown to Users.
        kind: What it measures, which decides its storage and display units.
        manual_entry: Whether a User can type it in, rather than only read it from a file.
        hidden_when_indoor: Whether it means nothing for an Indoor Workout.
    """

    key: str
    label: str
    kind: MetricKind
    manual_entry: bool
    hidden_when_indoor: bool


@dataclass(frozen=True)
class ActivityType:
    """A sport the system can record, and how its Workouts are measured and shown.

    Attributes:
        key: The stable value stored on each Workout.
        label: The name shown to Users.
        title_noun: The word after the weekday in a default title, e.g. "Saturday Run".
        takes_label: Whether the owner may name the sport, e.g. "Hike"; the label
            then replaces title_noun.
        color: The Calendar and badge color, as a CSS color.
        icon: The name of its icon in the frontend's icon set.
        metrics: The Metrics a Workout of this type takes, in display order.
        speed_display: Whether it shows pace or speed.
        distance_units: The unit distances are entered and shown in, per unit system.
        pace_distance: How many distance_units one pace is quoted per, e.g. 100 for
            "per 100 m".
        fit_sports: The .FIT file sport values that map to it (FR-WKT-003).
        fit_fallback: Whether a .FIT file whose sport no type lists becomes this
            type. Exactly one Activity Type sets it.
        cadence_unit: The unit its cadence is shown in, e.g. "spm" or "rpm".
        fit_cadence_scale: What a .FIT file's cadence is multiplied by to give
            cadence_unit; a running file counts strides, so a Run doubles it.
    """

    key: str
    label: str
    title_noun: str
    takes_label: bool
    color: str
    icon: str
    metrics: tuple[Metric, ...]
    speed_display: SpeedDisplay
    distance_units: Mapping[UnitSystem, LengthUnit]
    pace_distance: int
    fit_sports: tuple[str, ...]
    fit_fallback: bool
    cadence_unit: str
    fit_cadence_scale: int

    def takes_metric(self, key: str) -> bool:
        """Say whether this Activity Type records the Metric with the given key.

        Args:
            key: A Metric key, such as "elevation_gain".

        Returns:
            True if the Metric is one of this type's Metrics.
        """
        return any(metric.key == key for metric in self.metrics)


DISTANCE = Metric(
    key="distance",
    label="Distance",
    kind=MetricKind.LENGTH,
    manual_entry=True,
    hidden_when_indoor=False,
)
ELEVATION_GAIN = Metric(
    key="elevation_gain",
    label="Elevation Gain",
    kind=MetricKind.ELEVATION,
    manual_entry=True,
    # A treadmill or trainer has no real climb.
    hidden_when_indoor=True,
)
AVERAGE_HEART_RATE = Metric(
    key="average_heart_rate",
    label="Average heart rate",
    kind=MetricKind.HEART_RATE,
    manual_entry=True,
    hidden_when_indoor=False,
)

# The Metrics below are only read from .FIT files, never typed in (FR-MET-003).
MAX_HEART_RATE = Metric(
    key="max_heart_rate",
    label="Maximum heart rate",
    kind=MetricKind.HEART_RATE,
    manual_entry=False,
    hidden_when_indoor=False,
)
AVERAGE_CADENCE = Metric(
    key="average_cadence",
    label="Average cadence",
    kind=MetricKind.CADENCE,
    manual_entry=False,
    hidden_when_indoor=False,
)
MAX_SPEED = Metric(
    key="max_speed",
    label="Best speed",
    kind=MetricKind.SPEED,
    manual_entry=False,
    hidden_when_indoor=False,
)

METRICS: Mapping[str, Metric] = MappingProxyType(
    {
        metric.key: metric
        for metric in (
            DISTANCE,
            ELEVATION_GAIN,
            AVERAGE_HEART_RATE,
            MAX_HEART_RATE,
            AVERAGE_CADENCE,
            MAX_SPEED,
        )
    }
)

_KILOMETRES_OR_MILES = MappingProxyType(
    {UnitSystem.METRIC: LengthUnit.KILOMETRE, UnitSystem.IMPERIAL: LengthUnit.MILE}
)

ACTIVITY_TYPES: Mapping[str, ActivityType] = MappingProxyType(
    {
        activity_type.key: activity_type
        for activity_type in (
            ActivityType(
                key="run",
                label="Run",
                title_noun="Run",
                takes_label=False,
                color="#16a34a",
                icon="footprints",
                metrics=(
                    DISTANCE,
                    ELEVATION_GAIN,
                    AVERAGE_HEART_RATE,
                    MAX_HEART_RATE,
                    AVERAGE_CADENCE,
                    MAX_SPEED,
                ),
                speed_display=SpeedDisplay.PACE,
                distance_units=_KILOMETRES_OR_MILES,
                pace_distance=1,
                fit_sports=("running",),
                fit_fallback=False,
                cadence_unit="spm",
                fit_cadence_scale=2,
            ),
            ActivityType(
                key="swim",
                label="Swim",
                title_noun="Swim",
                takes_label=False,
                color="#2563eb",
                icon="waves",
                metrics=(DISTANCE, AVERAGE_HEART_RATE, MAX_HEART_RATE, AVERAGE_CADENCE, MAX_SPEED),
                speed_display=SpeedDisplay.PACE,
                distance_units=MappingProxyType(
                    {UnitSystem.METRIC: LengthUnit.METRE, UnitSystem.IMPERIAL: LengthUnit.YARD}
                ),
                pace_distance=100,
                fit_sports=("swimming",),
                fit_fallback=False,
                cadence_unit="strokes/min",
                fit_cadence_scale=1,
            ),
            ActivityType(
                key="ride",
                label="Ride",
                title_noun="Ride",
                takes_label=False,
                color="#dc2626",
                icon="bike",
                metrics=(
                    DISTANCE,
                    ELEVATION_GAIN,
                    AVERAGE_HEART_RATE,
                    MAX_HEART_RATE,
                    AVERAGE_CADENCE,
                    MAX_SPEED,
                ),
                speed_display=SpeedDisplay.SPEED,
                distance_units=_KILOMETRES_OR_MILES,
                pace_distance=1,
                fit_sports=("cycling",),
                fit_fallback=False,
                cadence_unit="rpm",
                fit_cadence_scale=1,
            ),
            ActivityType(
                key="other",
                label="Other",
                title_noun="Workout",
                takes_label=True,
                color="#6b7280",
                icon="activity",
                metrics=(
                    DISTANCE,
                    ELEVATION_GAIN,
                    AVERAGE_HEART_RATE,
                    MAX_HEART_RATE,
                    AVERAGE_CADENCE,
                    MAX_SPEED,
                ),
                speed_display=SpeedDisplay.SPEED,
                distance_units=_KILOMETRES_OR_MILES,
                pace_distance=1,
                fit_sports=(),
                # Any other single sport becomes Other, labelled with the sport (FR-WKT-003).
                fit_fallback=True,
                cadence_unit="rpm",
                fit_cadence_scale=1,
            ),
        )
    }
)


def get_activity_type(key: str) -> ActivityType:
    """Return the Activity Type stored under a key.

    Args:
        key: The value stored on a Workout, such as "run".

    Returns:
        Its definition.

    Raises:
        KeyError: If no Activity Type has that key.
    """
    return ACTIVITY_TYPES[key]


def activity_type_choices() -> list[tuple[str, str]]:
    """List every Activity Type as a model field choice.

    Returns:
        (key, label) pairs, in menu order.
    """
    return [(activity_type.key, activity_type.label) for activity_type in ACTIVITY_TYPES.values()]


def activity_type_for_fit_sport(sport: str) -> ActivityType:
    """Pick the Activity Type a .FIT file's sport maps to (FR-WKT-003).

    Args:
        sport: The file's sport, such as "running" or "hiking".

    Returns:
        The type listing that sport, or the fallback type for any other sport.
    """
    for activity_type in ACTIVITY_TYPES.values():
        if sport in activity_type.fit_sports:
            return activity_type
    return next(
        activity_type for activity_type in ACTIVITY_TYPES.values() if activity_type.fit_fallback
    )
