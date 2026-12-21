"""Reading .FIT activity files. The only module that imports fitdecode (ADR-0002)."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import IO, Any

import fitdecode

# A FIT header is 12 or 14 bytes, with ".FIT" at bytes 8 to 11.
_FIT_SIGNATURE = b".FIT"
# Degrees in one semicircle, the unit FIT positions are stored in.
_DEGREES_PER_SEMICIRCLE = 180 / 2**31


class FitReadError(Exception):
    """The file is not a complete, readable .FIT activity."""


@dataclass(frozen=True)
class FitSummary:
    """What a .FIT file says about its activity, in SI units (FR-WKT-002).

    Attributes:
        sport: The first session's sport, as the FIT profile names it.
        sub_sport: Its sub sport, such as "treadmill".
        start_time: When it started, as an aware UTC instant.
        duration: Timer time in whole seconds.
        distance: Metres, or None if not recorded.
        elevation_gain: Total ascent in metres, or None.
        average_heart_rate: Beats per minute, or None.
        max_heart_rate: Beats per minute, or None.
        average_cadence: Cycles per minute as the file counts them, or None.
        max_speed: Metres per second, or None.
        start_position: (latitude, longitude) in degrees, or None without GPS.
        device_id: Manufacturer, product and serial number, for duplicate checks.
        equipment: A readable name for the device, e.g. "Garmin fr945".
        session_count: How many sessions the file holds; more than one is multisport.
    """

    sport: str
    sub_sport: str
    start_time: datetime
    duration: int
    distance: float | None
    elevation_gain: float | None
    average_heart_rate: int | None
    max_heart_rate: int | None
    average_cadence: float | None
    max_speed: float | None
    start_position: tuple[float, float] | None
    device_id: str
    equipment: str
    session_count: int


@dataclass(frozen=True)
class FitSample:
    """One record of an activity, in SI units (FR-WKT-002).

    Attributes:
        offset: Seconds since the start of the activity.
        position: (latitude, longitude) in degrees, or None without GPS.
        speed: Metres per second, or None.
        heart_rate: Beats per minute, or None.
        cadence: Cycles per minute as the file counts them, or None.
    """

    offset: float
    position: tuple[float, float] | None
    speed: float | None
    heart_rate: int | None
    cadence: float | None


@dataclass(frozen=True)
class FitActivity:
    """Everything this system reads from a .FIT file: its summary and its samples."""

    summary: FitSummary
    samples: list[FitSample]


def looks_like_fit(head: bytes) -> bool:
    """Say whether a file's first bytes are a FIT header.

    Args:
        head: At least the first 12 bytes of the file.

    Returns:
        True if the header size and ".FIT" signature are where FIT puts them.
    """
    return len(head) >= 12 and head[0] in (12, 14) and head[8:12] == _FIT_SIGNATURE


def read_fit_summary(stream: IO[bytes]) -> FitSummary:
    """Read the summary of a .FIT activity file.

    Args:
        stream: The file, opened for binary reading.

    Returns:
        The first session's summary, and how many sessions there are.

    Raises:
        FitReadError: If the file cannot be decoded or holds no session.
    """
    return read_fit(stream).summary


def read_fit(stream: IO[bytes]) -> FitActivity:
    """Read a .FIT activity file's summary and its samples, in time order.

    The whole file is decoded, so its CRC is checked.

    Args:
        stream: The file, opened for binary reading.

    Returns:
        The first session's summary, and every record timed from its start.

    Raises:
        FitReadError: If the file cannot be decoded or holds no session.
    """
    sessions: list[Any] = []
    records: list[Any] = []
    file_id: Any = None
    try:
        with fitdecode.FitReader(stream) as reader:
            for frame in reader:
                if frame.frame_type != fitdecode.FIT_FRAME_DATA:
                    continue
                if frame.name == "record":
                    records.append(frame)
                elif frame.name == "session":
                    sessions.append(frame)
                elif frame.name == "file_id" and file_id is None:
                    file_id = frame
    except fitdecode.FitError as error:
        raise FitReadError(str(error)) from error
    if not sessions:
        raise FitReadError("The file holds no session.")
    summary = _summary(sessions[0], file_id, len(sessions))
    return FitActivity(summary=summary, samples=_samples(records, summary.start_time))


def _samples(records: list[Any], start: datetime) -> list[FitSample]:
    samples = []
    for record in records:
        timestamp = _value(record, "timestamp")
        if not isinstance(timestamp, datetime):
            continue
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=UTC)
        samples.append(
            FitSample(
                offset=(timestamp - start).total_seconds(),
                position=_position(record, "position_lat", "position_long"),
                speed=_number(_value(record, "enhanced_speed", "speed")),
                heart_rate=_whole(_value(record, "heart_rate")),
                cadence=_number(_value(record, "cadence")),
            )
        )
    return sorted(samples, key=lambda sample: sample.offset)


def _summary(session: Any, file_id: Any, session_count: int) -> FitSummary:  # noqa: ANN401 -- fitdecode frames are untyped
    start_time = _value(session, "start_time")
    if not isinstance(start_time, datetime):
        raise FitReadError("The session has no start time.")
    duration = _value(session, "total_timer_time", "total_elapsed_time")
    return FitSummary(
        sport=str(_value(session, "sport") or "generic"),
        sub_sport=str(_value(session, "sub_sport") or "generic"),
        start_time=start_time if start_time.tzinfo else start_time.replace(tzinfo=UTC),
        duration=round(duration) if isinstance(duration, int | float) else 0,
        distance=_number(_value(session, "total_distance")),
        elevation_gain=_number(_value(session, "total_ascent")),
        average_heart_rate=_whole(_value(session, "avg_heart_rate")),
        max_heart_rate=_whole(_value(session, "max_heart_rate")),
        # FIT names this subfield after the sport, e.g. avg_running_cadence.
        average_cadence=_number(_value(session, "avg_cadence", "avg_running_cadence")),
        max_speed=_number(_value(session, "enhanced_max_speed", "max_speed")),
        start_position=_position(session, "start_position_lat", "start_position_long"),
        device_id=_device_id(file_id),
        equipment=_equipment(file_id),
        session_count=session_count,
    )


def _value(frame: Any, *names: str) -> object:  # noqa: ANN401 -- fitdecode frames are untyped
    if frame is None:
        return None
    for name in names:
        if frame.has_field(name):
            value = frame.get_value(name)
            if value is not None:
                return value
    return None


def _number(value: object) -> float | None:
    return float(value) if isinstance(value, int | float) else None


def _whole(value: object) -> int | None:
    return round(value) if isinstance(value, int | float) else None


def _position(frame: Any, lat_field: str, lon_field: str) -> tuple[float, float] | None:  # noqa: ANN401 -- fitdecode frames are untyped
    lat = _value(frame, lat_field)
    lon = _value(frame, lon_field)
    if not isinstance(lat, int) or not isinstance(lon, int):
        return None
    return lat * _DEGREES_PER_SEMICIRCLE, lon * _DEGREES_PER_SEMICIRCLE


def _product(file_id: Any) -> object:  # noqa: ANN401 -- fitdecode frames are untyped
    # Garmin devices name their product through a subfield.
    return _value(file_id, "garmin_product", "product")


def _device_id(file_id: Any) -> str:  # noqa: ANN401 -- fitdecode frames are untyped
    parts = (_value(file_id, "manufacturer"), _product(file_id), _value(file_id, "serial_number"))
    return ":".join("" if part is None else str(part) for part in parts)


def _equipment(file_id: Any) -> str:  # noqa: ANN401 -- fitdecode frames are untyped
    manufacturer = _value(file_id, "manufacturer")
    product = _product(file_id)
    words = []
    # An unknown manufacturer or product arrives as a bare number, which names nothing.
    if isinstance(manufacturer, str):
        words.append(manufacturer.replace("_", " ").title())
    if isinstance(product, str):
        words.append(product)
    return " ".join(words)
