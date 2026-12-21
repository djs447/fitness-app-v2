"""Tests for reading a .FIT file's summary (FR-WKT-002, ADR-0002)."""

import io
from datetime import UTC, datetime

import pytest

from tests.fit_builder import FitDevice, FitSession, build_fit, track
from workouts.utils.fit_files import FitReadError, looks_like_fit, read_fit, read_fit_summary


def test_reads_the_session_summary() -> None:
    """The summary carries the session's sport, times, distance and Metrics."""
    start = datetime(2026, 7, 4, 13, 30, tzinfo=UTC)
    data = build_fit([FitSession(start_time=start, max_speed=4.5)])

    summary = read_fit_summary(io.BytesIO(data))

    assert summary.sport == "running"
    assert summary.start_time == start
    assert summary.duration == 1500
    assert summary.distance == 5000.0
    assert summary.elevation_gain == 40
    assert summary.average_heart_rate == 150
    assert summary.max_heart_rate == 178
    assert summary.average_cadence == 84
    assert summary.max_speed == 4.5
    assert summary.session_count == 1


def test_reads_the_start_position_in_degrees() -> None:
    """A GPS start is given in degrees, not the file's semicircles."""
    data = build_fit([FitSession(start_position=(40.015, -105.27))])

    summary = read_fit_summary(io.BytesIO(data))

    assert summary.start_position is not None
    lat, lon = summary.start_position
    assert lat == pytest.approx(40.015, abs=1e-6)
    assert lon == pytest.approx(-105.27, abs=1e-6)


def test_missing_fields_are_none() -> None:
    """A field the file does not record comes back as None."""
    data = build_fit([FitSession(average_heart_rate=None, distance=None, total_ascent=None)])

    summary = read_fit_summary(io.BytesIO(data))

    assert summary.average_heart_rate is None
    assert summary.distance is None
    assert summary.elevation_gain is None
    assert summary.start_position is None


def test_names_the_recording_device() -> None:
    """The device identifies duplicates, and its name becomes the Equipment."""
    data = build_fit(device=FitDevice(manufacturer=1, product=3113, serial_number=42))

    summary = read_fit_summary(io.BytesIO(data))

    assert summary.device_id == "garmin:fr945:42"
    assert summary.equipment == "Garmin fr945"


def test_counts_every_session() -> None:
    """A multisport file has more than one session."""
    data = build_fit([FitSession(sport="swimming"), FitSession(sport="cycling")])

    assert read_fit_summary(io.BytesIO(data)).session_count == 2


@pytest.mark.parametrize(
    "data",
    [b"", b"definitely not a fit file", build_fit()[:-5], build_fit(sessions=[])],
    ids=["empty", "text", "truncated", "no-session"],
)
def test_unreadable_files_raise(data: bytes) -> None:
    """A file that is not a complete activity cannot be read."""
    with pytest.raises(FitReadError):
        read_fit_summary(io.BytesIO(data))


def test_looks_like_fit_checks_the_header() -> None:
    """Only bytes that start with a FIT header look like a .FIT file."""
    assert looks_like_fit(build_fit()[:14])
    assert not looks_like_fit(b"PK\x03\x04 a zip file")


def test_reads_the_samples_in_time_order() -> None:
    """Each record becomes a sample timed from the start, with its position and Metrics."""
    # FR-WKT-002
    data = build_fit(records=track(3))

    samples = read_fit(io.BytesIO(data)).samples

    assert [sample.offset for sample in samples] == [0, 1, 2]
    first = samples[0]
    assert first.position is not None
    assert first.position[0] == pytest.approx(40.015, abs=1e-6)
    assert first.speed == 3.0
    assert first.heart_rate == 140
    assert first.cadence == 80


def test_a_file_without_records_has_no_samples() -> None:
    """A file with only its summary has no samples."""
    assert read_fit(io.BytesIO(build_fit())).samples == []
