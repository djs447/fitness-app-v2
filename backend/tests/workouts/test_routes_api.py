"""Tests for Routes, their thumbnails and Metric series, and re-processing."""

from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from social.constants import Visibility
from tests.factories import BlockFactory, FollowFactory, UserFactory, WorkoutFactory
from tests.fit_builder import FitSession, build_fit, track
from workouts import tasks
from workouts.managers.fit_upload import FitUploadManager
from workouts.models import MetricSeries, Route, Workout
from workouts.utils.storage import fit_file_path


def uploaded(
    owner: User,
    data: bytes,
    visibility: str = Visibility.EVERYONE,
) -> Workout:
    """Accept a file for a User and read it, as the request and the task would.

    Args:
        owner: The uploading User.
        data: The file's bytes.
        visibility: The Workout's Visibility.

    Returns:
        The Workout, read and refreshed.
    """
    file = SimpleUploadedFile("activity.fit", data)
    workout = FitUploadManager.accept(owner, file, visibility=visibility, time_zone="UTC")
    FitUploadManager.process(workout.pk)
    workout.refresh_from_db()
    return workout


def with_gps(count: int = 50) -> bytes:
    """Return a Run file with `count` GPS samples.

    Args:
        count: How many samples.

    Returns:
        The file's bytes.
    """
    return build_fit(records=track(count))


def url(name: str, workout: Workout) -> str:
    """Return the URL of one of a Workout's endpoints.

    Args:
        name: The URL name in the workouts namespace.
        workout: The Workout.

    Returns:
        The URL.
    """
    return reverse(f"workouts:{name}", args=[workout.pk])


@pytest.mark.django_db
def test_reading_stores_the_route_and_series(user: User) -> None:
    """A file with GPS samples gets a Route, a thumbnail and Metric series."""
    # FR-WKT-002
    workout = uploaded(user, with_gps(50))

    route = Route.objects.get(workout=workout)
    assert len(route.points) == 50
    assert route.points[0] == pytest.approx([40.015, -105.2705], abs=1e-6)
    assert "<svg" in route.thumbnail_svg
    series = MetricSeries.objects.get(workout=workout)
    assert series.elapsed[:3] == [0, 1, 2]
    assert series.heart_rate is not None
    assert series.heart_rate[:2] == [140, 141]
    # A Run counts steps, double the file's strides.
    assert series.cadence is not None
    assert series.cadence[0] == 160


@pytest.mark.django_db
def test_long_tracks_are_cut_to_a_thousand_points(user: User) -> None:
    """A long Route and its series keep at most 1,000 points, first and last included."""
    data = build_fit([FitSession(timer_time=3000)], records=track(3000, step=0.00001))

    workout = uploaded(user, data)

    route = Route.objects.get(workout=workout)
    series = MetricSeries.objects.get(workout=workout)
    assert len(route.points) == 1000
    assert len(series.elapsed) == 1000
    assert series.elapsed[0] == 0
    assert series.elapsed[-1] == 2999


@pytest.mark.django_db
def test_indoor_workout_has_no_route(user: User) -> None:
    """An Indoor Workout keeps its series but has no Route (FR-MET-006)."""
    data = build_fit([FitSession(sub_sport="treadmill")], records=track(20))

    workout = uploaded(user, data)

    assert not Route.objects.filter(workout=workout).exists()
    assert MetricSeries.objects.filter(workout=workout).exists()


@pytest.mark.django_db
def test_file_without_gps_has_no_route(user: User) -> None:
    """Samples without positions make series but no Route."""
    records = [r.__class__(offset=r.offset, heart_rate=r.heart_rate) for r in track(10)]

    workout = uploaded(user, build_fit(records=records))

    assert not Route.objects.filter(workout=workout).exists()
    series = MetricSeries.objects.get(workout=workout)
    assert series.speed is None
    assert series.heart_rate is not None


def test_owner_and_viewers_get_the_route(signed_in_client: APIClient, user: User) -> None:
    """Anyone who can see the Workout gets its Route and thumbnail (FR-MET-005, FR-SOC-007)."""
    follow = FollowFactory.create(follower=user)
    workout = uploaded(follow.followed, with_gps(), visibility=Visibility.FOLLOWERS)

    route = signed_in_client.get(url("route", workout))
    thumbnail = signed_in_client.get(url("route-thumbnail", workout))
    detail = signed_in_client.get(url("detail", workout)).json()

    assert route.status_code == status.HTTP_200_OK
    assert len(route.json()["points"]) == 50
    assert thumbnail.status_code == status.HTTP_200_OK
    assert thumbnail["Content-Type"] == "image/svg+xml"
    assert b"<svg" in thumbnail.content
    assert detail["has_route"] is True


@pytest.mark.parametrize(
    "visibility", [Visibility.FOLLOWERS, Visibility.ONLY_ME], ids=["followers", "only-me"]
)
def test_route_of_a_workout_i_cannot_see_is_not_found(
    signed_in_client: APIClient, visibility: str
) -> None:
    """A Route, thumbnail and series answer 404 to anyone who cannot see the Workout."""
    # NFR-SEC-005
    workout = uploaded(UserFactory.create(), with_gps(), visibility=visibility)

    for name in ("route", "route-thumbnail", "metric-series"):
        assert signed_in_client.get(url(name, workout)).status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.parametrize("viewer_is_blocker", [True, False])
def test_route_is_not_served_across_a_block(
    signed_in_client: APIClient, user: User, viewer_is_blocker: bool
) -> None:
    """A Block in either direction hides the Route with the Workout."""
    # FR-SOC-012
    owner = UserFactory.create()
    workout = uploaded(owner, with_gps())
    if viewer_is_blocker:
        BlockFactory.create(blocker=user, blocked=owner)
    else:
        BlockFactory.create(blocker=owner, blocked=user)

    assert signed_in_client.get(url("route", workout)).status_code == status.HTTP_404_NOT_FOUND


def test_hidden_route_is_kept_from_everyone_but_the_owner(
    signed_in_client: APIClient, user: User
) -> None:
    """A hidden Route is neither shown nor returned to others; its Metrics still are."""
    # FR-WKT-025
    workout = uploaded(UserFactory.create(), with_gps())
    workout.hide_route = True
    workout.save()

    detail = signed_in_client.get(url("detail", workout)).json()

    assert detail["has_route"] is False
    assert signed_in_client.get(url("route", workout)).status_code == status.HTTP_404_NOT_FOUND
    assert (
        signed_in_client.get(url("route-thumbnail", workout)).status_code
        == status.HTTP_404_NOT_FOUND
    )
    assert signed_in_client.get(url("metric-series", workout)).status_code == status.HTTP_200_OK


def test_owner_still_sees_their_hidden_route(signed_in_client: APIClient, user: User) -> None:
    """The owner keeps their own hidden Route, marked as hidden."""
    workout = uploaded(user, with_gps())
    workout.hide_route = True
    workout.save()

    detail = signed_in_client.get(url("detail", workout)).json()

    assert detail["has_route"] is True
    assert detail["hide_route"] is True
    assert signed_in_client.get(url("route", workout)).status_code == status.HTTP_200_OK


def test_feed_cards_say_whether_a_route_is_shown(signed_in_client: APIClient, user: User) -> None:
    """The Feed's cards carry has_route, so a thumbnail shows only when visible."""
    # FR-FEED-005
    with_route = uploaded(user, with_gps())
    manual = WorkoutFactory.create(owner=user)

    results = signed_in_client.get(reverse("workouts:feed")).json()["results"]

    flags = {item["id"]: item["has_route"] for item in results}
    assert flags == {with_route.pk: True, manual.pk: False}


def test_owner_can_hide_the_route(signed_in_client: APIClient, user: User) -> None:
    """The owner hides a Route by editing the Workout (FR-WKT-025)."""
    workout = uploaded(user, with_gps())

    response = signed_in_client.patch(url("detail", workout), {"hide_route": True}, format="json")

    assert response.status_code == status.HTTP_200_OK
    workout.refresh_from_db()
    assert workout.hide_route


def test_series_carry_each_recorded_metric(signed_in_client: APIClient, user: User) -> None:
    """The series give elapsed time and each Metric recorded over it (FR-MET-004)."""
    workout = uploaded(user, with_gps(5))

    body = signed_in_client.get(url("metric-series", workout)).json()

    assert body["elapsed"] == [0, 1, 2, 3, 4]
    assert body["speed"] == pytest.approx([3.0, 3.1, 3.2, 3.3, 3.4])
    assert body["heart_rate"] == [140, 141, 142, 143, 144]


def test_manual_entry_has_no_route_or_series(signed_in_client: APIClient, user: User) -> None:
    """A Manual Entry has no Route and no series (FR-WKT-011)."""
    workout = WorkoutFactory.create(owner=user)

    for name in ("route", "route-thumbnail", "metric-series"):
        assert signed_in_client.get(url(name, workout)).status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["route", "route-thumbnail", "metric-series"])
def test_visitor_is_refused(api_client: APIClient, name: str) -> None:
    """Routes and series need a signed-in User."""
    # FR-AUTH-009
    response = api_client.get(reverse(f"workouts:{name}", args=[1]))

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_reprocessing_fills_in_new_data_and_keeps_the_owners_edits(user: User) -> None:
    """Re-processing swaps in the file's data, keeping the title and settings the owner chose."""
    # FR-WKT-007
    workout = uploaded(user, with_gps())
    Route.objects.filter(workout=workout).delete()
    MetricSeries.objects.filter(workout=workout).delete()
    Workout.objects.filter(pk=workout.pk).update(
        title="My tempo", hide_route=True, max_heart_rate=None
    )

    FitUploadManager.reprocess(workout.pk)

    workout.refresh_from_db()
    assert workout.processing_status == "ready"
    assert workout.title == "My tempo"
    assert workout.hide_route
    assert workout.max_heart_rate == 178
    assert Route.objects.filter(workout=workout).exists()
    assert MetricSeries.objects.filter(workout=workout).exists()


@pytest.mark.django_db
def test_failed_reprocessing_keeps_the_old_data(
    user: User,
    private_fit_storage: Any,  # noqa: ANN401 -- the conftest storage fixture
) -> None:
    """If the file can no longer be read, the Workout stays Ready with its old data."""
    # FR-WKT-007
    workout = uploaded(user, with_gps())
    broken = fit_file_path(workout, "broken.fit")
    private_fit_storage.save(broken, SimpleUploadedFile("broken.fit", b"not a fit file"))
    Workout.objects.filter(pk=workout.pk).update(fit_file=broken)

    FitUploadManager.reprocess(workout.pk)

    workout.refresh_from_db()
    assert workout.processing_status == "ready"
    assert workout.distance == 5000.0
    assert Route.objects.filter(workout=workout).exists()


@pytest.mark.django_db
def test_command_queues_every_ready_upload(user: User, monkeypatch: pytest.MonkeyPatch) -> None:
    """The management command queues each Ready FIT Upload for re-processing."""
    queued: list[int] = []
    monkeypatch.setattr(tasks.reprocess_fit_upload, "delay", queued.append)
    ready = uploaded(user, with_gps())
    uploaded(user, build_fit()[:-5])  # Failed
    WorkoutFactory.create(owner=user)  # Manual Entry

    call_command("reprocess_fit_uploads")

    assert queued == [ready.pk]


@pytest.mark.django_db
def test_admin_queues_selected_uploads(monkeypatch: pytest.MonkeyPatch, user: User) -> None:
    """A site operator can re-process selected Workouts from the admin list."""
    queued: list[int] = []
    monkeypatch.setattr(tasks.reprocess_fit_upload, "delay", queued.append)
    workout = uploaded(user, with_gps())
    client = APIClient()
    client.force_login(UserFactory.create(is_staff=True, is_superuser=True))

    client.post(
        reverse("admin:workouts_workout_changelist"),
        {"action": "reprocess", "_selected_action": [workout.pk]},
    )

    assert queued == [workout.pk]
