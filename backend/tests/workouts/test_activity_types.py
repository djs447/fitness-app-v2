"""Tests for the Activity Type definitions and the endpoint that serves them."""

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from workouts.activity_types import ACTIVITY_TYPES, METRICS, get_activity_type


def test_launch_activity_types_are_run_swim_ride_and_other() -> None:
    """The system offers exactly the four launch Activity Types, in menu order."""
    # FR-MET-001
    assert list(ACTIVITY_TYPES) == ["run", "swim", "ride", "other"]


def test_every_activity_type_lists_only_defined_metrics() -> None:
    """An Activity Type can only take Metrics that have a definition."""
    for activity_type in ACTIVITY_TYPES.values():
        for metric in activity_type.metrics:
            assert METRICS[metric.key] is metric


def test_swim_takes_no_elevation_gain() -> None:
    """A Swim has no Elevation Gain; the other launch types do."""
    takes_elevation = {
        key: get_activity_type(key).takes_metric("elevation_gain") for key in ACTIVITY_TYPES
    }

    assert takes_elevation == {"run": True, "swim": False, "ride": True, "other": True}


def test_elevation_gain_does_not_apply_indoors() -> None:
    """Elevation Gain is defined as hidden when the Workout is Indoor."""
    assert METRICS["elevation_gain"].hidden_when_indoor
    assert not METRICS["distance"].hidden_when_indoor


def test_unknown_activity_type_is_refused() -> None:
    """Looking up a key with no definition raises, rather than guessing a sport."""
    with pytest.raises(KeyError):
        get_activity_type("rowing")


@pytest.mark.django_db
def test_visitor_is_refused_the_activity_types(api_client: APIClient) -> None:
    """The definitions, like every endpoint, need a signed-in User."""
    response = api_client.get(reverse("workouts:activity-types"))

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_activity_types_endpoint_serves_the_definitions(signed_in_client: APIClient) -> None:
    """The SPA reads each Activity Type's Metrics and units from the API, not its own copy."""
    response = signed_in_client.get(reverse("workouts:activity-types"))

    assert response.status_code == status.HTTP_200_OK
    by_key = {item["key"]: item for item in response.json()}
    assert list(by_key) == ["run", "swim", "ride", "other"]
    assert by_key["swim"]["distance_units"] == {"metric": "m", "imperial": "yd"}
    assert by_key["swim"]["pace_distance"] == 100
    assert by_key["ride"]["speed_display"] == "speed"
    assert by_key["other"]["takes_label"] is True
    # A Swim takes no Elevation Gain; the last three are read only from .FIT files.
    assert [m["key"] for m in by_key["swim"]["metrics"]] == [
        "distance",
        "average_heart_rate",
        "max_heart_rate",
        "average_cadence",
        "max_speed",
    ]
    assert by_key["run"]["cadence_unit"] == "spm"
    elevation = next(m for m in by_key["run"]["metrics"] if m["key"] == "elevation_gain")
    assert elevation == {
        "key": "elevation_gain",
        "name": "Elevation Gain",
        "kind": "elevation",
        "manual_entry": True,
        "hidden_when_indoor": True,
    }
