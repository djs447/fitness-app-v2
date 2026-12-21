from datetime import datetime, timedelta

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from workouts.activity_types import (
    METRICS,
    ActivityType,
    activity_type_for_fit_sport,
    get_activity_type,
)
from workouts.constants import (
    FAILED_WORKOUT_RETENTION_DAYS,
    FIT_GENERIC_SPORT,
    FIT_INDOOR_SUB_SPORTS,
    FIT_MAX_BYTES,
    OTHER_LABEL_MAX_LENGTH,
    FailureReason,
    ProcessingStatus,
    UploadRejection,
    WorkoutSource,
)
from workouts.managers.manual_entry import ManualEntryManager
from workouts.models import Workout
from workouts.utils.fit_files import FitReadError, FitSummary, looks_like_fit, read_fit_summary
from workouts.utils.time_zones import is_known_time_zone, zone_at


class FitUploadManager:
    """The rules for a Workout made from an uploaded .FIT file (FR-WKT-001 to FR-WKT-009).

    The request checks and stores the file and creates a Processing Workout;
    a Celery task then calls process() to make it Ready or Failed.
    """

    @classmethod
    def rejection(cls, file: UploadedFile[bytes]) -> UploadRejection | None:
        """Say why a file must be refused at upload, before any Workout exists.

        Args:
            file: The uploaded file.

        Returns:
            The reason, or None if the file may be accepted (FR-WKT-006).
        """
        if file.size is not None and file.size > FIT_MAX_BYTES:
            return UploadRejection.TOO_LARGE
        name = file.name or ""
        head = file.read(14)
        file.seek(0)
        if not name.lower().endswith(".fit") or not looks_like_fit(head):
            return UploadRejection.NOT_FIT
        return None

    @classmethod
    def accept(
        cls, owner: User, file: UploadedFile[bytes], *, visibility: str | None, time_zone: str
    ) -> Workout:
        """Store an accepted file and create its Processing Workout, then queue reading.

        Args:
            owner: The uploading User.
            file: A file that passed rejection().
            visibility: The chosen Visibility, or None for the owner's default.
            time_zone: The uploader's browser zone, used if the file has no GPS.

        Returns:
            The new Processing Workout.
        """
        workout = Workout(
            owner=owner,
            source=WorkoutSource.FIT_UPLOAD,
            processing_status=ProcessingStatus.PROCESSING,
            visibility=visibility or owner.default_visibility,
            time_zone=time_zone if is_known_time_zone(time_zone) else "",
        )
        workout.fit_file.save(file.name or "upload.fit", file, save=False)
        workout.save()
        # Read only once the Workout is committed, or the task could miss it.
        transaction.on_commit(lambda: cls.queue_reading(workout.pk))
        return workout

    @classmethod
    def queue_reading(cls, workout_id: int) -> None:
        """Hand a Processing Workout to the Celery worker that reads its file.

        Args:
            workout_id: The Workout's id.
        """
        # tasks imports this module, so importing it at the top would be circular.
        from workouts.tasks import read_fit_upload

        read_fit_upload.delay(workout_id)

    @classmethod
    def process(cls, workout_id: int) -> None:
        """Read a Processing Workout's file and make it Ready or Failed.

        Idempotent: a Workout already Ready or Failed, or deleted, is left alone.

        Args:
            workout_id: The Workout's id.
        """
        with transaction.atomic():
            workout = (
                Workout.objects.select_for_update()
                .filter(pk=workout_id, processing_status=ProcessingStatus.PROCESSING)
                .first()
            )
            if workout is None:
                return
            try:
                with workout.fit_file.open("rb") as stream:
                    summary = read_fit_summary(stream)
            except FitReadError:
                cls._fail(workout, FailureReason.UNREADABLE)
                return
            if summary.session_count > 1 or summary.sport == "multisport":
                cls._fail(workout, FailureReason.MULTISPORT)
                return
            if summary.duration <= 0:
                cls._fail(workout, FailureReason.NO_DURATION)
                return
            duplicate = cls._duplicate_of(workout, summary)
            if duplicate is not None:
                cls._fail(workout, FailureReason.DUPLICATE, duplicate_of=duplicate)
                return
            cls._fill(workout, summary)

    @classmethod
    def update(cls, workout: Workout, values: dict[str, object]) -> Workout:
        """Save the owner's changes to a FIT Upload's editable fields (FR-WKT-023).

        Args:
            workout: The FIT Upload.
            values: Title, description, Visibility or allow-comments.

        Returns:
            The saved Workout.
        """
        for name, value in values.items():
            setattr(workout, name, value)
        # An emptied title falls back to the default, as for a Manual Entry (FR-WKT-021).
        if not workout.title and workout.start_time is not None and workout.activity_type:
            workout.title = ManualEntryManager.default_title(
                get_activity_type(workout.activity_type),
                workout.other_label,
                workout.start_time,
                workout.time_zone,
            )
        workout.save()
        return workout

    @classmethod
    def delete_old_failed(cls, now: datetime | None = None) -> int:
        """Delete Failed Workouts older than 30 days; their files go with them (FR-WKT-009).

        Args:
            now: The current time; defaults to now.

        Returns:
            How many Workouts were deleted.
        """
        cutoff = (now or timezone.now()) - timedelta(days=FAILED_WORKOUT_RETENTION_DAYS)
        # Each deletion fires post_delete, which deletes the Workout's file.
        deleted, _ = Workout.objects.filter(
            processing_status=ProcessingStatus.FAILED, created_at__lt=cutoff
        ).delete()
        return deleted

    @classmethod
    def _duplicate_of(cls, workout: Workout, summary: FitSummary) -> Workout | None:
        # FR-WKT-005: the same User's Ready Workout with the same start and device.
        return (
            Workout.objects.ready()
            .filter(
                owner=workout.owner,
                start_time=summary.start_time,
                device_id=summary.device_id,
            )
            .exclude(pk=workout.pk)
            .order_by("pk")
            .first()
        )

    @classmethod
    def _fail(
        cls, workout: Workout, reason: FailureReason, duplicate_of: Workout | None = None
    ) -> None:
        workout.processing_status = ProcessingStatus.FAILED
        workout.failure_reason = reason.label
        workout.duplicate_of = duplicate_of
        workout.save()

    @classmethod
    def _fill(cls, workout: Workout, summary: FitSummary) -> None:
        activity_type = activity_type_for_fit_sport(summary.sport)
        indoor = summary.sub_sport in FIT_INDOOR_SUB_SPORTS
        workout.activity_type = activity_type.key
        workout.other_label = cls._label(activity_type, summary.sport)
        workout.indoor = indoor
        workout.start_time = summary.start_time
        workout.time_zone = cls._time_zone(workout, summary)
        workout.duration = summary.duration
        workout.device_id = summary.device_id
        workout.equipment = summary.equipment
        cadence = summary.average_cadence
        recorded = {
            "distance": summary.distance,
            "elevation_gain": summary.elevation_gain,
            "average_heart_rate": summary.average_heart_rate,
            "max_heart_rate": summary.max_heart_rate,
            "average_cadence": None
            if cadence is None
            else cadence * activity_type.fit_cadence_scale,
            "max_speed": summary.max_speed,
        }
        # Keep only the Metrics this Activity Type takes, as Manual Entry does (FR-WKT-010.1).
        for key, value in recorded.items():
            applies = activity_type.takes_metric(key) and not (
                indoor and METRICS[key].hidden_when_indoor
            )
            setattr(workout, key, value if applies else None)
        workout.title = ManualEntryManager.default_title(
            activity_type, workout.other_label, workout.start_time, workout.time_zone
        )
        workout.processing_status = ProcessingStatus.READY
        workout.save()

    @classmethod
    def _label(cls, activity_type: ActivityType, sport: str) -> str:
        # A sport with no type of its own names the Other Workout, e.g. "Hiking".
        if not activity_type.takes_label or sport == FIT_GENERIC_SPORT or sport.isdigit():
            return ""
        return sport.replace("_", " ").title()[:OTHER_LABEL_MAX_LENGTH]

    @classmethod
    def _time_zone(cls, workout: Workout, summary: FitSummary) -> str:
        # The zone where it started, if the file knows; else the uploader's browser zone.
        if summary.start_position is not None:
            zone = zone_at(*summary.start_position)
            if zone is not None:
                return zone
        return workout.time_zone or "UTC"
