from datetime import datetime
from typing import Any

from django.core.files.uploadedfile import UploadedFile
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from accounts.models import User
from social.constants import Visibility
from workouts.activity_types import ActivityType, Metric, activity_type_choices
from workouts.constants import LengthUnit, MetricKind, SpeedDisplay
from workouts.managers.fit_upload import FitUploadManager
from workouts.managers.manual_entry import ManualEntryManager
from workouts.models import MetricSeries, Route, Workout
from workouts.utils.time_zones import is_known_time_zone

# Heart rates outside this range are typing mistakes, not Workouts.
MIN_HEART_RATE = 20
MAX_HEART_RATE = 250


class MetricSerializer(serializers.Serializer[Metric]):
    """One Metric definition, as the SPA needs it to build forms and cards."""

    key = serializers.CharField()
    # "label" would shadow DRF's own Field.label, so the API calls it name.
    name = serializers.CharField(source="label")
    kind = serializers.ChoiceField(choices=MetricKind.choices)
    manual_entry = serializers.BooleanField()
    hidden_when_indoor = serializers.BooleanField()


class DistanceUnitsSerializer(serializers.Serializer[dict[str, LengthUnit]]):
    """The unit an Activity Type's distances are entered and shown in, per unit system."""

    metric = serializers.ChoiceField(choices=LengthUnit.choices)
    imperial = serializers.ChoiceField(choices=LengthUnit.choices)


class ActivityTypeSerializer(serializers.Serializer[ActivityType]):
    """One Activity Type definition (FR-MET-002), read-only."""

    key = serializers.ChoiceField(choices=activity_type_choices())
    name = serializers.CharField(source="label")
    takes_label = serializers.BooleanField()
    color = serializers.CharField()
    icon = serializers.CharField()
    metrics = MetricSerializer(many=True)
    cadence_unit = serializers.CharField()
    speed_display = serializers.ChoiceField(choices=SpeedDisplay.choices)
    distance_units = DistanceUnitsSerializer()
    pace_distance = serializers.IntegerField()


class WorkoutOwnerSerializer(serializers.ModelSerializer[User]):
    """Who a Workout belongs to, as a Workout Card shows them."""

    class Meta:
        model = User
        fields = ("id", "username", "display_name")
        read_only_fields = fields


@extend_schema_field(
    {
        "type": "string",
        "example": "2026-07-04T07:30",
        "description": "Wall-clock time in the Workout's time_zone, with no UTC offset.",
    }
)
class LocalDateTimeField(serializers.Field):  # type: ignore[type-arg]  # DRF's Field generics add nothing here
    """A naive local datetime, read and written without any UTC offset."""

    default_error_messages = {  # noqa: RUF012 -- DRF's own convention for error messages
        "invalid": "Enter a date and time such as 2026-07-04T07:30, with no UTC offset.",
    }

    def to_internal_value(self, data: Any) -> datetime:  # noqa: ANN401 -- raw JSON input
        """Parse an ISO 8601 date and time that carries no offset.

        Args:
            data: The submitted value.

        Returns:
            A naive datetime.
        """
        try:
            parsed = datetime.fromisoformat(str(data))
        except ValueError:
            self.fail("invalid")
        # The zone is its own field; an offset here would say something different.
        if parsed.tzinfo is not None:
            self.fail("invalid")
        return parsed

    def to_representation(self, value: datetime) -> str:
        """Write a naive datetime as ISO 8601 to the second.

        Args:
            value: A naive local datetime.

        Returns:
            Its ISO 8601 text.
        """
        return value.isoformat(timespec="seconds")


WORKOUT_FIELDS = (
    "activity_type",
    "other_label",
    "title",
    "description",
    "start_local",
    "time_zone",
    "duration",
    "distance",
    "elevation_gain",
    "average_heart_rate",
    "indoor",
    "visibility",
    "allow_comments",
    "location",
)


class WorkoutSerializer(serializers.ModelSerializer[Workout]):
    """A Workout as the API reads it: every field, whatever its Processing Status."""

    owner = WorkoutOwnerSerializer(read_only=True)
    # Null while a FIT Upload is Processing and its file has not named the sport.
    activity_type = serializers.ChoiceField(
        choices=activity_type_choices(), allow_null=True, read_only=True
    )
    start_local = LocalDateTimeField(allow_null=True, read_only=True)
    # Annotated by InteractionAccess.with_counts(); a Workout just created has none yet.
    like_count = serializers.IntegerField(read_only=True, default=0)
    comment_count = serializers.IntegerField(read_only=True, default=0)
    viewer_has_liked = serializers.BooleanField(read_only=True, default=False)
    # Annotated by RouteAccess.with_route_flag(): whether the viewer is shown a Route.
    has_route = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = Workout
        fields = (
            "id",
            "owner",
            *WORKOUT_FIELDS,
            "start_time",
            "equipment",
            "source",
            "processing_status",
            "max_heart_rate",
            "average_cadence",
            "max_speed",
            "failure_reason",
            "duplicate_of",
            "hide_route",
            "has_route",
            "like_count",
            "comment_count",
            "viewer_has_liked",
        )
        read_only_fields = fields

    def to_representation(self, instance: Workout) -> dict[str, Any]:
        """Read a Workout, with an Activity Type not yet known given as null.

        Args:
            instance: The Workout.

        Returns:
            Its fields.
        """
        data: dict[str, Any] = super().to_representation(instance)
        data["activity_type"] = instance.activity_type or None
        return data


class ManualEntrySerializer(serializers.ModelSerializer[Workout]):
    """A Manual Entry as the API writes it (FR-WKT-010, FR-WKT-024).

    Writing checks the complete set of values, the Workout's saved ones merged
    with any changes, against its Activity Type, so an edit cannot leave a
    Metric the new type does not take. Responses use WorkoutSerializer.
    """

    activity_type = serializers.ChoiceField(choices=activity_type_choices())
    start_local = LocalDateTimeField()

    class Meta:
        model = Workout
        fields = WORKOUT_FIELDS
        extra_kwargs = {  # noqa: RUF012 -- DRF reads this Meta option as a plain dict
            "time_zone": {"required": True, "allow_blank": False},
            "duration": {"required": True, "allow_null": False, "min_value": 1},
            "distance": {"min_value": 0},
            "elevation_gain": {"min_value": 0},
            "average_heart_rate": {"min_value": MIN_HEART_RATE, "max_value": MAX_HEART_RATE},
            # Left out, it becomes the owner's Default Visibility (FR-SOC-005).
            "visibility": {"required": False},
        }

    def to_representation(self, instance: Workout) -> dict[str, Any]:
        """Answer a write with the Workout as it is read.

        Args:
            instance: The saved Workout.

        Returns:
            Its fields, as WorkoutSerializer gives them.
        """
        return WorkoutSerializer(instance, context=self.context).data

    def validate_time_zone(self, value: str) -> str:
        """Accept only IANA zone names.

        Args:
            value: The submitted zone.

        Returns:
            The zone, unchanged.

        Raises:
            ValidationError: If the zone is unknown.
        """
        if not is_known_time_zone(value):
            raise serializers.ValidationError("Choose a time zone such as America/Denver.")
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Check the Workout's values as they will be after this write.

        Args:
            attrs: The fields that passed their own checks.

        Returns:
            The fields, unchanged.

        Raises:
            ValidationError: With a message per field that breaks an Activity Type rule.
        """
        current = ManualEntryManager.current_values(self.instance) if self.instance else {}
        errors = ManualEntryManager.errors({**current, **attrs})
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data: dict[str, Any]) -> Workout:
        """Save a new Manual Entry for the signed-in User.

        Args:
            validated_data: The checked fields.

        Returns:
            The saved Workout.
        """
        return ManualEntryManager.create(self.context["request"].user, validated_data)

    def update(self, instance: Workout, validated_data: dict[str, Any]) -> Workout:
        """Save changes to a Manual Entry.

        Args:
            instance: The Workout being edited.
            validated_data: The checked, changed fields.

        Returns:
            The saved Workout.
        """
        return ManualEntryManager.update(instance, validated_data)


class FitUploadSerializer(serializers.Serializer[Workout]):
    """A .FIT file to upload, with the uploader's choices (FR-WKT-001, FR-WKT-006).

    Responses use WorkoutSerializer.
    """

    file = serializers.FileField(write_only=True)
    # Left out, it becomes the owner's Default Visibility (FR-SOC-005).
    visibility = serializers.ChoiceField(choices=Visibility.choices, required=False)
    # The browser's zone, used when the file has no GPS to find the zone by.
    time_zone = serializers.CharField(required=False, default="")

    def validate_file(self, value: UploadedFile[bytes]) -> UploadedFile[bytes]:
        """Refuse a file that is too large or not .FIT, saying why (FR-WKT-006).

        Args:
            value: The uploaded file.

        Returns:
            The file, unchanged.

        Raises:
            ValidationError: With the reason the file is refused.
        """
        rejection = FitUploadManager.rejection(value)
        if rejection is not None:
            raise serializers.ValidationError(rejection.label)
        return value

    def create(self, validated_data: dict[str, Any]) -> Workout:
        """Store the file and create its Processing Workout.

        Args:
            validated_data: The checked fields.

        Returns:
            The new Workout.
        """
        return FitUploadManager.accept(
            self.context["request"].user,
            validated_data["file"],
            visibility=validated_data.get("visibility"),
            time_zone=validated_data["time_zone"],
        )

    def to_representation(self, instance: Workout) -> dict[str, Any]:
        """Answer the upload with the Workout as it is read.

        Args:
            instance: The new Workout.

        Returns:
            Its fields, as WorkoutSerializer gives them.
        """
        return WorkoutSerializer(instance, context=self.context).data


class FitUploadEditSerializer(serializers.ModelSerializer[Workout]):
    """What the owner may change on a FIT Upload: never its recorded data (FR-WKT-024).

    Responses use WorkoutSerializer.
    """

    class Meta:
        model = Workout
        fields = ("title", "description", "visibility", "allow_comments", "hide_route")

    def update(self, instance: Workout, validated_data: dict[str, Any]) -> Workout:
        """Save the changes; an emptied title falls back to the default.

        Args:
            instance: The FIT Upload being edited.
            validated_data: The checked, changed fields.

        Returns:
            The saved Workout.
        """
        return FitUploadManager.update(instance, validated_data)

    def to_representation(self, instance: Workout) -> dict[str, Any]:
        """Answer an edit with the Workout as it is read.

        Args:
            instance: The saved Workout.

        Returns:
            Its fields, as WorkoutSerializer gives them.
        """
        return WorkoutSerializer(instance, context=self.context).data


class RouteSerializer(serializers.ModelSerializer[Route]):
    """A Route's points, for the Workout page's map (FR-MET-005)."""

    points = serializers.ListField(
        child=serializers.ListField(child=serializers.FloatField(), min_length=2, max_length=2),
        help_text="[latitude, longitude] pairs in degrees, start first.",
    )

    class Meta:
        model = Route
        fields = ("points",)
        read_only_fields = fields


class MetricSeriesSerializer(serializers.ModelSerializer[MetricSeries]):
    """The Metrics recorded over a Workout, for its charts (FR-MET-004).

    Every list shares the elapsed axis; a Metric not recorded is null.
    """

    elapsed = serializers.ListField(child=serializers.IntegerField())
    speed = serializers.ListField(
        child=serializers.FloatField(allow_null=True), allow_null=True, help_text="m/s"
    )
    heart_rate = serializers.ListField(
        child=serializers.FloatField(allow_null=True), allow_null=True, help_text="bpm"
    )
    cadence = serializers.ListField(
        child=serializers.FloatField(allow_null=True),
        allow_null=True,
        help_text="In the Activity Type's cadence unit.",
    )

    class Meta:
        model = MetricSeries
        fields = ("elapsed", "speed", "heart_rate", "cadence")
        read_only_fields = fields
