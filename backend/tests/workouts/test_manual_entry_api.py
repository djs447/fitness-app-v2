"""Tests for creating, editing and deleting Manual Entry Workouts through the API."""

from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from social.constants import Visibility
from tests.factories import UserFactory, WorkoutFactory
from workouts.constants import ProcessingStatus, WorkoutSource
from workouts.models import Workout


def manual_entry_payload(**overrides: Any) -> dict[str, Any]:  # noqa: ANN401 -- JSON values
    """Build a valid Manual Entry request body from a factory-built Workout.

    Args:
        **overrides: Request fields to replace or add.

    Returns:
        The JSON body, with the start time as local wall-clock time in its zone.
    """
    workout = WorkoutFactory.build()
    assert workout.start_time is not None
    local_start = workout.start_time.astimezone(ZoneInfo(workout.time_zone))
    payload: dict[str, Any] = {
        "activity_type": workout.activity_type,
        "title": workout.title,
        "description": workout.description,
        "start_local": local_start.replace(tzinfo=None).isoformat(timespec="minutes"),
        "time_zone": workout.time_zone,
        "duration": workout.duration,
        "distance": workout.distance,
        "elevation_gain": workout.elevation_gain,
        "average_heart_rate": workout.average_heart_rate,
        "location": workout.location,
        "visibility": workout.visibility,
    }
    payload.update(overrides)
    return payload


def create(client: APIClient, **overrides: Any) -> Any:  # noqa: ANN401 -- test response
    """POST a Manual Entry with the given changes to a valid body.

    Args:
        client: The client to send it with.
        **overrides: Request fields to replace or add.

    Returns:
        The API response.
    """
    return client.post(reverse("workouts:list"), manual_entry_payload(**overrides), format="json")


# ---- Creating (FR-WKT-010) ----------------------------------------------------


@pytest.mark.django_db
def test_visitor_cannot_create_a_workout(api_client: APIClient) -> None:
    """Only a signed-in User can enter a Workout."""
    response = create(api_client)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert not Workout.objects.exists()


def test_user_creates_a_ready_manual_entry(signed_in_client: APIClient, user: User) -> None:
    """A Manual Entry belongs to its author and is Ready at once."""
    response = create(signed_in_client, distance=10000, elevation_gain=120.5)

    assert response.status_code == status.HTTP_201_CREATED
    workout = Workout.objects.get(pk=response.json()["id"])
    assert workout.owner == user
    assert workout.source == WorkoutSource.MANUAL_ENTRY
    assert workout.processing_status == ProcessingStatus.READY
    # SI units in storage: metres, whatever unit the User typed in.
    assert workout.distance == 10000
    assert workout.elevation_gain == 120.5


def test_start_time_is_read_in_the_workouts_time_zone(signed_in_client: APIClient) -> None:
    """Local wall-clock time plus the Workout's zone becomes a UTC instant."""
    # FR-WKT-021
    response = create(signed_in_client, start_local="2026-07-04T07:30", time_zone="America/Denver")

    assert response.status_code == status.HTTP_201_CREATED
    workout = Workout.objects.get(pk=response.json()["id"])
    assert workout.start_time == datetime(2026, 7, 4, 13, 30, tzinfo=UTC)
    assert workout.time_zone == "America/Denver"
    assert response.json()["start_local"] == "2026-07-04T07:30:00"


def test_only_activity_type_start_and_duration_are_required(signed_in_client: APIClient) -> None:
    """Every other Manual Entry field may be left out."""
    response = signed_in_client.post(
        reverse("workouts:list"),
        {
            "activity_type": "swim",
            "start_local": "2026-07-04T07:30",
            "time_zone": "UTC",
            "duration": 1500,
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["distance"] is None


def test_missing_required_fields_are_named(signed_in_client: APIClient) -> None:
    """Leaving out a required field says which one."""
    response = signed_in_client.post(reverse("workouts:list"), {}, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert {"activity_type", "start_local", "time_zone", "duration"} <= set(response.json())


def test_blank_title_defaults_to_the_local_weekday_and_activity_type(
    signed_in_client: APIClient,
) -> None:
    """The default title uses the weekday in the Workout's zone, not in UTC."""
    # FR-WKT-021: 22:30 on Friday in Los Angeles is already Saturday in UTC.
    response = create(
        signed_in_client,
        title="",
        start_local="2026-12-18T22:30",
        time_zone="America/Los_Angeles",
    )

    assert response.json()["title"] == "Friday Run"


@pytest.mark.parametrize(
    ("other_label", "expected_title"), [("Hike", "Friday Hike"), ("", "Friday Workout")]
)
def test_other_default_title_uses_its_label(
    signed_in_client: APIClient, other_label: str, expected_title: str
) -> None:
    """An Other Workout is titled with its label, or "Workout" without one."""
    # FR-WKT-021
    response = create(
        signed_in_client,
        activity_type="other",
        other_label=other_label,
        title="",
        start_local="2026-12-18T09:00",
        time_zone="UTC",
    )

    assert response.json()["title"] == expected_title


def test_label_is_refused_for_a_type_that_takes_none(signed_in_client: APIClient) -> None:
    """Only an Activity Type that takes a label, such as Other, accepts one."""
    response = create(signed_in_client, activity_type="run", other_label="Hike")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "other_label" in response.json()


def test_elevation_gain_is_refused_for_a_swim(signed_in_client: APIClient) -> None:
    """A Swim takes no Elevation Gain, so the server rejects one."""
    response = create(signed_in_client, activity_type="swim", elevation_gain=30)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "elevation_gain" in response.json()


def test_elevation_gain_is_refused_for_an_indoor_workout(signed_in_client: APIClient) -> None:
    """A treadmill Run has no real climb, so Elevation Gain is refused."""
    response = create(signed_in_client, indoor=True, elevation_gain=30)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "elevation_gain" in response.json()


def test_unknown_activity_type_is_refused(signed_in_client: APIClient) -> None:
    """An Activity Type with no definition cannot be recorded."""
    response = create(signed_in_client, activity_type="rowing")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "activity_type" in response.json()


def test_start_time_in_the_future_is_refused(signed_in_client: APIClient) -> None:
    """A Workout cannot start after the moment it is entered."""
    tomorrow = timezone.now() + timedelta(days=1)

    response = create(
        signed_in_client,
        start_local=tomorrow.replace(tzinfo=None).isoformat(timespec="minutes"),
        time_zone="UTC",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "start_local" in response.json()


@pytest.mark.parametrize("start_local", ["2026-07-04T07:30+02:00", "not a time"])
def test_start_local_must_be_wall_clock_time(signed_in_client: APIClient, start_local: str) -> None:
    """The start is a local time with no offset; the zone comes in its own field."""
    response = create(signed_in_client, start_local=start_local)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "start_local" in response.json()


def test_unknown_time_zone_is_refused(signed_in_client: APIClient) -> None:
    """The time zone must be an IANA zone name."""
    response = create(signed_in_client, time_zone="Mars/Olympus_Mons")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "time_zone" in response.json()


@pytest.mark.parametrize("field", ["duration", "distance", "elevation_gain", "average_heart_rate"])
def test_negative_values_are_refused(signed_in_client: APIClient, field: str) -> None:
    """No Metric of a Workout is ever negative."""
    response = create(signed_in_client, **{field: -1})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert field in response.json()


def test_zero_duration_is_refused(signed_in_client: APIClient) -> None:
    """A Workout lasts at least one second."""
    response = create(signed_in_client, duration=0)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "duration" in response.json()


def test_visibility_defaults_to_the_users_default_visibility(signed_in_client: APIClient) -> None:
    """Leaving Visibility out applies the author's Default Visibility."""
    # FR-SOC-005
    payload = manual_entry_payload()
    del payload["visibility"]

    response = signed_in_client.post(reverse("workouts:list"), payload, format="json")

    assert response.json()["visibility"] == Visibility.FOLLOWERS


def test_comments_are_allowed_unless_turned_off(signed_in_client: APIClient) -> None:
    """Allow comments starts on, and the author can turn it off when entering."""
    # FR-INT-006
    allowed = create(signed_in_client)
    turned_off = create(signed_in_client, allow_comments=False)

    assert allowed.json()["allow_comments"] is True
    assert turned_off.json()["allow_comments"] is False


# ---- Reading one Workout ------------------------------------------------------


def test_owner_reads_their_workout(signed_in_client: APIClient, user: User) -> None:
    """The response carries the owner and every entered field."""
    workout = WorkoutFactory.create(owner=user, visibility=Visibility.ONLY_ME)

    response = signed_in_client.get(reverse("workouts:detail", args=[workout.pk]))

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["owner"] == {
        "id": user.pk,
        "username": user.username,
        "display_name": user.display_name,
    }
    assert body["title"] == workout.title
    assert body["location"] == workout.location


def test_another_users_private_workout_is_not_found(signed_in_client: APIClient) -> None:
    """A Workout the viewer may not see answers as if it did not exist."""
    # NFR-SEC-005
    workout = WorkoutFactory.create(visibility=Visibility.ONLY_ME)

    response = signed_in_client.get(reverse("workouts:detail", args=[workout.pk]))

    assert response.status_code == status.HTTP_404_NOT_FOUND


# ---- Editing (FR-WKT-023, FR-WKT-024) -----------------------------------------


def test_owner_edits_every_field_of_a_manual_entry(signed_in_client: APIClient, user: User) -> None:
    """Every field of a Manual Entry can change, Activity Type and times included."""
    workout = WorkoutFactory.create(owner=user)

    response = signed_in_client.patch(
        reverse("workouts:detail", args=[workout.pk]),
        manual_entry_payload(
            activity_type="swim",
            elevation_gain=None,
            title="Pool session",
            start_local="2026-07-04T07:30",
            time_zone="Europe/Paris",
            duration=2400,
            visibility=Visibility.ONLY_ME,
        ),
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    workout.refresh_from_db()
    assert workout.activity_type == "swim"
    assert workout.title == "Pool session"
    assert workout.start_time == datetime(2026, 7, 4, 5, 30, tzinfo=UTC)
    assert workout.duration == 2400
    assert workout.visibility == Visibility.ONLY_ME


def test_changing_to_a_type_that_takes_no_elevation_needs_it_cleared(
    signed_in_client: APIClient, user: User
) -> None:
    """A Run with Elevation Gain cannot silently become a Swim that keeps it."""
    workout = WorkoutFactory.create(owner=user, elevation_gain=50)

    response = signed_in_client.patch(
        reverse("workouts:detail", args=[workout.pk]), {"activity_type": "swim"}, format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "elevation_gain" in response.json()


def test_clearing_the_title_restores_the_default(signed_in_client: APIClient, user: User) -> None:
    """An emptied title falls back to the weekday and Activity Type again."""
    workout = WorkoutFactory.create(
        owner=user,
        start_time=datetime(2026, 12, 18, 12, 0, tzinfo=UTC),
        time_zone="UTC",
    )

    response = signed_in_client.patch(
        reverse("workouts:detail", args=[workout.pk]), {"title": ""}, format="json"
    )

    assert response.json()["title"] == "Friday Run"


def test_another_user_cannot_edit_a_workout_they_can_see(signed_in_client: APIClient) -> None:
    """Seeing an Everyone Workout gives no right to change it."""
    workout = WorkoutFactory.create(visibility=Visibility.EVERYONE)

    response = signed_in_client.patch(
        reverse("workouts:detail", args=[workout.pk]), {"title": "Mine now"}, format="json"
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
    workout.refresh_from_db()
    assert workout.title != "Mine now"


# ---- Deleting (FR-WKT-026) ----------------------------------------------------


def test_owner_deletes_their_workout(signed_in_client: APIClient, user: User) -> None:
    """The owner can delete any of their Workouts."""
    workout = WorkoutFactory.create(owner=user)

    response = signed_in_client.delete(reverse("workouts:detail", args=[workout.pk]))

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not Workout.objects.filter(pk=workout.pk).exists()


def test_another_user_cannot_delete_a_workout(signed_in_client: APIClient) -> None:
    """Only the owner can delete a Workout."""
    workout = WorkoutFactory.create(owner=UserFactory.create(), visibility=Visibility.EVERYONE)

    response = signed_in_client.delete(reverse("workouts:detail", args=[workout.pk]))

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert Workout.objects.filter(pk=workout.pk).exists()
