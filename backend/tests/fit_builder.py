"""Builds small but valid .FIT activity files in memory, for tests of FIT Uploads.

fitdecode only reads .FIT files, so tests make their own: a file_id message
naming the device, then one session message per sport. Only the fields a test
gives are written, so a test can leave out any of them.
"""

import struct
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

# Seconds from the Unix epoch to the FIT epoch, 1989-12-31T00:00:00Z.
FIT_EPOCH = datetime(1989, 12, 31, tzinfo=UTC)
# FIT base types: struct format and base type number.
_TYPES = {
    "enum": ("B", 0x00),
    "uint8": ("B", 0x02),
    "uint16": ("H", 0x84),
    "sint32": ("i", 0x85),
    "uint32": ("I", 0x86),
    "uint32z": ("I", 0x8C),
}
# The FIT profile's numbers for the sports and sub sports tests use.
SPORTS = {"generic": 0, "running": 1, "cycling": 2, "swimming": 5, "hiking": 17}
SUB_SPORTS = {"generic": 0, "treadmill": 1, "indoor_cycling": 6, "lap_swimming": 17}
_CRC_TABLE = (
    0x0000, 0xCC01, 0xD801, 0x1400, 0xF001, 0x3C00, 0x2800, 0xE401,
    0xA001, 0x6C00, 0x7800, 0xB401, 0x5000, 0x9C01, 0x8801, 0x4400,
)  # fmt: skip


@dataclass
class FitSession:
    """One session of an activity, in plain units; None leaves a field out."""

    start_time: datetime = field(default_factory=lambda: datetime(2026, 7, 4, 13, 30, tzinfo=UTC))
    sport: str = "running"
    sub_sport: str = "generic"
    timer_time: float | None = 1500.0
    distance: float | None = 5000.0
    total_ascent: int | None = 40
    average_heart_rate: int | None = 150
    max_heart_rate: int | None = 178
    average_cadence: int | None = 84
    max_speed: float | None = 4.25
    start_position: tuple[float, float] | None = None


@dataclass
class FitDevice:
    """The recording device the file's file_id message names."""

    manufacturer: int = 1
    product: int = 3113
    serial_number: int = 3_456_789_012


def build_fit(sessions: list[FitSession] | None = None, device: FitDevice | None = None) -> bytes:
    """Encode an activity file with a file_id message and one session message each.

    Args:
        sessions: The sessions to write; one default Run when left out.
        device: The recording device; a default Garmin when left out.

    Returns:
        The bytes of a .FIT file, with valid header and file CRCs.
    """
    device = device or FitDevice()
    sessions = sessions if sessions is not None else [FitSession()]
    records = _message(
        0,
        0,
        [
            (0, "enum", 4),  # type: activity
            (1, "uint16", device.manufacturer),
            (2, "uint16", device.product),
            (3, "uint32z", device.serial_number),
            (4, "uint32", _fit_time(sessions[0].start_time if sessions else FIT_EPOCH)),
        ],
    )
    for session in sessions:
        records += _message(1, 18, _session_fields(session))
    header = struct.pack("<BBHI4s", 14, 0x20, 2132, len(records), b".FIT")
    header += struct.pack("<H", _crc(header))
    body = header + records
    return body + struct.pack("<H", _crc(body))


def _session_fields(session: FitSession) -> list[tuple[int, str, int]]:
    end = session.start_time + timedelta(seconds=session.timer_time or 0)
    fields: list[tuple[int, str, int | None]] = [
        (253, "uint32", _fit_time(end)),
        (2, "uint32", _fit_time(session.start_time)),
        (5, "enum", SPORTS[session.sport]),
        (6, "enum", SUB_SPORTS[session.sub_sport]),
        (7, "uint32", _scaled(session.timer_time, 1000)),
        (8, "uint32", _scaled(session.timer_time, 1000)),
        (9, "uint32", _scaled(session.distance, 100)),
        (16, "uint8", session.average_heart_rate),
        (17, "uint8", session.max_heart_rate),
        (18, "uint8", session.average_cadence),
        (22, "uint16", session.total_ascent),
        (125, "uint32", _scaled(session.max_speed, 1000)),
    ]
    if session.start_position is not None:
        lat, lon = session.start_position
        fields += [(3, "sint32", _semicircles(lat)), (4, "sint32", _semicircles(lon))]
    return [(num, kind, value) for num, kind, value in fields if value is not None]


def _message(local: int, global_number: int, fields: list[tuple[int, str, int]]) -> bytes:
    definition = struct.pack("<BBBHB", 0x40 | local, 0, 0, global_number, len(fields))
    data = struct.pack("<B", local)
    for number, kind, value in fields:
        fmt, base_type = _TYPES[kind]
        definition += struct.pack("<BBB", number, struct.calcsize(fmt), base_type)
        data += struct.pack(f"<{fmt}", value)
    return definition + data


def _fit_time(instant: datetime) -> int:
    return int((instant - FIT_EPOCH).total_seconds())


def _scaled(value: float | None, scale: int) -> int | None:
    return None if value is None else round(value * scale)


def _semicircles(degrees: float) -> int:
    return round(degrees * (2**31 / 180))


def _crc(data: bytes) -> int:
    crc = 0
    for byte in data:
        for nibble in (byte & 0x0F, byte >> 4):
            tmp = _CRC_TABLE[crc & 0x0F]
            crc = (crc >> 4) & 0x0FFF
            crc = crc ^ tmp ^ _CRC_TABLE[nibble]
    return crc
