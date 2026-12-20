"""Helpers for a Workout's local time zone (FR-WKT-021, FR-MET-008)."""

from datetime import datetime
from functools import cache
from zoneinfo import ZoneInfo, available_timezones


@cache
def _known_time_zones() -> frozenset[str]:
    # Reading the zone database touches the disk, so do it once per process.
    return frozenset(available_timezones())


def is_known_time_zone(name: str) -> bool:
    """Say whether a name is an IANA time zone this system can use.

    Args:
        name: A zone name, such as "America/Denver".

    Returns:
        True if the zone database has it.
    """
    return name in _known_time_zones()


def local_to_utc(local: datetime, time_zone: str) -> datetime:
    """Turn wall-clock time in a zone into an aware instant.

    A time that occurs twice when clocks go back takes its first occurrence.

    Args:
        local: A naive datetime, read as local time in time_zone.
        time_zone: A known IANA zone name.

    Returns:
        The same moment as an aware datetime.
    """
    return local.replace(tzinfo=ZoneInfo(time_zone))


def weekday_in(instant: datetime, time_zone: str) -> str:
    """Name the weekday of an instant as seen in a zone.

    Args:
        instant: An aware datetime.
        time_zone: A known IANA zone name.

    Returns:
        The English weekday name, such as "Saturday".
    """
    return instant.astimezone(ZoneInfo(time_zone)).strftime("%A")
