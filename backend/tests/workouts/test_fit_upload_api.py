"""Tests for FIT Upload: accepting a file, reading it, downloading it, and cleanup."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from social.constants import Visibility
from tests.factories import UserFactory, WorkoutFactory
from tests.fit_builder import FitDevice, FitSession, build_fit
from workouts import tasks
from workouts.constants import ProcessingStatus, WorkoutSource
from workouts.managers.fit_upload import FitUploadManager
from workouts.models import Workout


@pytest.fixture
def queued(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Record the Workouts queued for reading instead of sending them to Celery.

    Args:
        monkeypatch: pytest's fixture for undoing the swap after the test.

    Returns:
        The ids passed to the reading task, in order.
    """
    ids: list[int] = []
    monkeypatch.setattr(tasks.read_fit_upload, "delay", ids.append)
    return ids


def upload(client: APIClient, data: bytes, name: str = "morning.fit", **fields: str) -> Any:  # noqa: ANN401 -- DRF test response
    """Upload a file as the client's User.

    Args:
        client: The signed-in client.
        data: The file's bytes.
        name: The file's name.
        **fields: Other form fields, such as visibility.

    Returns:
        The response.
    """
    file = SimpleUploadedFile(name, data, content_type="application/octet-stream")
    return client.post(reverse("workouts:upload"), {"file": file, **fields}, format="multipart")


def uploaded(owner: User, data: bytes, time_zone: str = "America/Denver") -> Workout:
    """Accept a file for a User and read it, as the request and the task would.

    Args:
        owner: The uploading User.
        data: The file's bytes.
        time_zone: The uploader's browser time zone.

    Returns:
        The Workout, read and refreshed.
    """
    file = SimpleUploadedFile("activity.fit", data)
    workout = FitUploadManager.accept(owner, file, visibility=None, time_zone=time_zone)
    FitUploadManager.process(workout.pk)
    workout.refresh_from_db()
    return workout


@pytest.mark.django_db
def test_visitor_is_refused(api_client: APIClient) -> None:
    """Uploading needs a signed-in User."""
    # FR-AUTH-009
    response = upload(api_client, build_fit())

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_accepted_file_creates_a_processing_workout(
    signed_in_client: APIClient,
    user: User,
    queued: list[int],
    django_capture_on_commit_callbacks: Any,  # noqa: ANN401 -- pytest-django fixture
    private_fit_storage: FileSystemStorage,
) -> None:
    """An accepted file at once makes one Processing Workout and queues it for reading."""
    # FR-WKT-001
    with django_capture_on_commit_callbacks(execute=True):
        response = upload(signed_in_client, build_fit(), time_zone="America/Denver")

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["processing_status"] == ProcessingStatus.PROCESSING
    assert body["source"] == WorkoutSource.FIT_UPLOAD
    workout = Workout.objects.get()
    assert workout.owner == user
    assert queued == [workout.pk]
    # Stored privately under a generated name, never the User's file name (ADR-0003).
    name = str(workout.fit_file.name)
    assert private_fit_storage.exists(name)
    assert "morning" not in name


def test_upload_takes_my_default_visibility(
    signed_in_client: APIClient, user: User, queued: list[int]
) -> None:
    """Without a choice, an upload takes the owner's Default Visibility."""
    # FR-SOC-005
    user.default_visibility = Visibility.ONLY_ME
    user.save()

    upload(signed_in_client, build_fit())

    assert Workout.objects.get().visibility == Visibility.ONLY_ME


def test_upload_takes_a_chosen_visibility(signed_in_client: APIClient, queued: list[int]) -> None:
    """The uploader can choose the Visibility."""
    upload(signed_in_client, build_fit(), visibility=Visibility.EVERYONE)

    assert Workout.objects.get().visibility == Visibility.EVERYONE


@pytest.mark.parametrize(
    ("data", "name", "reason"),
    [
        (b"hello", "notes.txt", "That is not a .FIT file."),
        (b"PK\x03\x04 zipped", "activity.fit", "That is not a .FIT file."),
    ],
    ids=["wrong-name", "wrong-content"],
)
def test_rejects_files_that_are_not_fit(
    signed_in_client: APIClient, queued: list[int], data: bytes, name: str, reason: str
) -> None:
    """A file that is not .FIT is refused with the reason, and no Workout is made."""
    # FR-WKT-006
    response = upload(signed_in_client, data, name=name)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["file"] == [reason]
    assert not Workout.objects.exists()


def test_rejects_files_over_25_mb(signed_in_client: APIClient, queued: list[int]) -> None:
    """A file over 25 MB is refused with the reason, and no Workout is made."""
    # FR-WKT-006
    data = build_fit() + b"\0" * (25 * 1024 * 1024)

    response = upload(signed_in_client, data)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["file"] == ["That file is larger than 25 MB."]
    assert not Workout.objects.exists()


@pytest.mark.django_db
def test_reading_fills_in_the_workout(user: User) -> None:
    """A read file makes the Workout Ready with its recorded data and a default title."""
    # FR-WKT-002, FR-WKT-021
    start = datetime(2026, 7, 4, 13, 30, tzinfo=UTC)  # a Saturday
    workout = uploaded(user, build_fit([FitSession(start_time=start)]))

    assert workout.processing_status == ProcessingStatus.READY
    assert workout.activity_type == "run"
    assert workout.start_time == start
    assert workout.duration == 1500
    assert workout.distance == 5000.0
    assert workout.elevation_gain == 40
    assert workout.average_heart_rate == 150
    assert workout.max_heart_rate == 178
    # A running file counts strides; a Run shows steps per minute.
    assert workout.average_cadence == 168
    assert workout.max_speed == 4.25
    assert workout.equipment == "Garmin fr945"
    assert workout.title == "Saturday Run"
    assert not workout.indoor


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("sport", "activity_type", "label"),
    [
        ("running", "run", ""),
        ("swimming", "swim", ""),
        ("cycling", "ride", ""),
        ("hiking", "other", "Hiking"),
        ("generic", "other", ""),
    ],
)
def test_sport_maps_to_an_activity_type(
    user: User, sport: str, activity_type: str, label: str
) -> None:
    """The file's sport picks the Activity Type; any other sport is Other with its name."""
    # FR-WKT-003
    workout = uploaded(user, build_fit([FitSession(sport=sport)]))

    assert workout.activity_type == activity_type
    assert workout.other_label == label


@pytest.mark.django_db
def test_swim_keeps_no_elevation_gain(user: User) -> None:
    """A Swim takes no Elevation Gain, even if the file records one."""
    # FR-WKT-010.1
    workout = uploaded(user, build_fit([FitSession(sport="swimming", total_ascent=12)]))

    assert workout.elevation_gain is None


@pytest.mark.django_db
def test_indoor_sub_sport_marks_the_workout_indoor(user: User) -> None:
    """A treadmill or trainer file is an Indoor Workout, without Elevation Gain."""
    # FR-WKT-002
    workout = uploaded(user, build_fit([FitSession(sub_sport="treadmill")]))

    assert workout.indoor
    assert workout.elevation_gain is None


@pytest.mark.django_db
def test_time_zone_comes_from_the_gps_start(user: User) -> None:
    """With GPS, the Workout's zone is where it started, not the uploader's browser."""
    # FR-WKT-021, FR-MET-008
    session = FitSession(start_position=(48.8566, 2.3522))

    workout = uploaded(user, build_fit([session]), time_zone="America/Denver")

    assert workout.time_zone == "Europe/Paris"


@pytest.mark.django_db
def test_time_zone_falls_back_to_the_browser(user: User) -> None:
    """Without GPS, the Workout takes the uploader's browser zone."""
    workout = uploaded(user, build_fit(), time_zone="America/Denver")

    assert workout.time_zone == "America/Denver"


@pytest.mark.django_db
def test_multisport_file_fails(user: User) -> None:
    """A multisport file becomes Failed, saying such files are not yet supported."""
    # FR-WKT-004
    data = build_fit([FitSession(sport="swimming"), FitSession(sport="cycling")])

    workout = uploaded(user, data)

    assert workout.processing_status == ProcessingStatus.FAILED
    assert workout.failure_reason == "Multisport files are not supported yet."


@pytest.mark.django_db
def test_unreadable_file_fails(user: User) -> None:
    """A file that looks like .FIT but cannot be read becomes Failed with a reason."""
    workout = uploaded(user, build_fit()[:-5])

    assert workout.processing_status == ProcessingStatus.FAILED
    assert workout.failure_reason == "This file could not be read as an activity."


@pytest.mark.django_db
def test_same_start_and_device_fails_as_a_duplicate(user: User) -> None:
    """A file matching one already uploaded is Failed, linking to the existing Workout."""
    # FR-WKT-005
    first = uploaded(user, build_fit())

    second = uploaded(user, build_fit())

    assert second.processing_status == ProcessingStatus.FAILED
    assert second.failure_reason == "You have already uploaded this Workout."
    assert second.duplicate_of == first


@pytest.mark.django_db
def test_another_device_or_user_is_not_a_duplicate(user: User) -> None:
    """Only the same User's Workout from the same device is a duplicate."""
    uploaded(user, build_fit())

    other_device = uploaded(user, build_fit(device=FitDevice(serial_number=7)))
    other_user = uploaded(UserFactory.create(), build_fit())

    assert other_device.processing_status == ProcessingStatus.READY
    assert other_user.processing_status == ProcessingStatus.READY


@pytest.mark.django_db
def test_reading_twice_changes_nothing(user: User) -> None:
    """The reading task is idempotent: running it again leaves the Workout as it was."""
    workout = uploaded(user, build_fit())
    title = workout.title

    FitUploadManager.process(workout.pk)

    workout.refresh_from_db()
    assert workout.processing_status == ProcessingStatus.READY
    assert workout.title == title


def test_failed_workout_shows_its_reason_to_the_owner(
    signed_in_client: APIClient, user: User
) -> None:
    """My Workouts gives a Failed Workout's reason and duplicate link to its owner."""
    # FR-WKT-009
    first = uploaded(user, build_fit())
    uploaded(user, build_fit())

    results = signed_in_client.get(reverse("workouts:mine")).json()["results"]

    failed = results[0]
    assert failed["processing_status"] == ProcessingStatus.FAILED
    assert failed["failure_reason"] == "You have already uploaded this Workout."
    assert failed["duplicate_of"] == first.pk


def test_owner_downloads_the_original_file(signed_in_client: APIClient, user: User) -> None:
    """Only the owner can download the original file, byte for byte."""
    # FR-WKT-007, NFR-SEC-006
    data = build_fit()
    workout = uploaded(user, data)

    response = signed_in_client.get(reverse("workouts:fit-file", args=[workout.pk]))

    assert response.status_code == status.HTTP_200_OK
    assert b"".join(response.streaming_content) == data  # type: ignore[attr-defined]  # FileResponse streams
    assert "attachment" in response["Content-Disposition"]


def test_others_cannot_download_the_file(signed_in_client: APIClient) -> None:
    """Even a Workout open to Everyone keeps its file to its owner."""
    # NFR-SEC-006
    workout = uploaded(UserFactory.create(), build_fit())
    workout.visibility = Visibility.EVERYONE
    workout.save()

    response = signed_in_client.get(reverse("workouts:fit-file", args=[workout.pk]))

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_manual_entry_has_no_file(signed_in_client: APIClient, user: User) -> None:
    """A Manual Entry has no file to download."""
    workout = WorkoutFactory.create(owner=user)

    response = signed_in_client.get(reverse("workouts:fit-file", args=[workout.pk]))

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_visitor_cannot_download(api_client: APIClient) -> None:
    """Downloading needs a signed-in User."""
    response = api_client.get(reverse("workouts:fit-file", args=[1]))

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_recorded_data_of_an_upload_cannot_be_edited(
    signed_in_client: APIClient, user: User
) -> None:
    """The owner can retitle a FIT Upload, but its recorded data stays as read."""
    # FR-WKT-023, FR-WKT-024
    workout = uploaded(user, build_fit())

    response = signed_in_client.patch(
        reverse("workouts:detail", args=[workout.pk]),
        {"title": "Tempo", "distance": 1, "duration": 1, "visibility": Visibility.EVERYONE},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    workout.refresh_from_db()
    assert workout.title == "Tempo"
    assert workout.visibility == Visibility.EVERYONE
    assert workout.distance == 5000.0
    assert workout.duration == 1500


@pytest.mark.django_db
def test_deleting_a_workout_deletes_its_file(
    user: User,
    private_fit_storage: FileSystemStorage,
    django_capture_on_commit_callbacks: Any,  # noqa: ANN401 -- pytest-django fixture
) -> None:
    """A Workout's file goes with it (FR-WKT-026)."""
    workout = uploaded(user, build_fit())
    name = str(workout.fit_file.name)

    with django_capture_on_commit_callbacks(execute=True):
        workout.delete()

    assert not private_fit_storage.exists(name)


@pytest.mark.django_db
def test_cleanup_deletes_failed_workouts_older_than_30_days(
    user: User,
    private_fit_storage: FileSystemStorage,
    django_capture_on_commit_callbacks: Any,  # noqa: ANN401 -- pytest-django fixture
) -> None:
    """The daily job deletes Failed Workouts over 30 days old, with their files."""
    # FR-WKT-009
    old_failed = uploaded(user, build_fit()[:-5])
    recent_failed = uploaded(user, build_fit(device=FitDevice(serial_number=1))[:-5])
    old_ready = uploaded(user, build_fit(device=FitDevice(serial_number=2)))
    long_ago = timezone.now() - timedelta(days=31)
    Workout.objects.filter(pk__in=[old_failed.pk, old_ready.pk]).update(created_at=long_ago)

    with django_capture_on_commit_callbacks(execute=True):
        deleted = FitUploadManager.delete_old_failed()

    assert deleted == 1
    assert set(Workout.objects.values_list("pk", flat=True)) == {recent_failed.pk, old_ready.pk}
    assert not private_fit_storage.exists(str(old_failed.fit_file.name))
