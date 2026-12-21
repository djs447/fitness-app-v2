"""Turning a .FIT file's samples into a stored Route, Metric series and thumbnail."""

import math
from collections.abc import Sequence

from workouts.constants import MAX_TRACK_POINTS, THUMBNAIL_HEIGHT, THUMBNAIL_WIDTH
from workouts.utils.fit_files import FitSample

# Six decimal places of a degree is about 10 cm: finer than any GPS.
_COORDINATE_DIGITS = 6
_THUMBNAIL_PADDING = 12


def downsample[T](items: Sequence[T], limit: int = MAX_TRACK_POINTS) -> list[T]:
    """Keep at most `limit` items, evenly spaced, always keeping the first and last.

    Args:
        items: The items, in order.
        limit: The most to keep; at least 2.

    Returns:
        The kept items, in order.
    """
    if len(items) <= limit:
        return list(items)
    last = len(items) - 1
    return [items[round(n * last / (limit - 1))] for n in range(limit)]


def route_points(samples: Sequence[FitSample]) -> list[list[float]]:
    """The Route as [latitude, longitude] pairs, at most 1,000 of them.

    Args:
        samples: The file's samples, in time order.

    Returns:
        The positions recorded, or an empty list with fewer than two.
    """
    points = [
        [
            round(sample.position[0], _COORDINATE_DIGITS),
            round(sample.position[1], _COORDINATE_DIGITS),
        ]
        for sample in samples
        if sample.position is not None
    ]
    return downsample(points) if len(points) >= 2 else []


def metric_series(
    samples: Sequence[FitSample], cadence_scale: int
) -> dict[str, list[float | None] | list[int] | None]:
    """The Metrics recorded over the Workout, sharing one elapsed-time axis.

    Args:
        samples: The file's samples, in time order.
        cadence_scale: What the file's cadence is multiplied by for the Activity Type.

    Returns:
        "elapsed" in whole seconds, and "speed", "heart_rate" and "cadence",
        each None when the file never recorded it.
    """
    kept = downsample(samples)

    def series(values: list[float | None]) -> list[float | None] | None:
        return values if any(value is not None for value in values) else None

    return {
        "elapsed": [round(sample.offset) for sample in kept],
        "speed": series([sample.speed for sample in kept]),
        "heart_rate": series([sample.heart_rate for sample in kept]),
        "cadence": series([None if s.cadence is None else s.cadence * cadence_scale for s in kept]),
    }


def route_thumbnail_svg(points: Sequence[Sequence[float]], color: str) -> str:
    """Draw a Route's line, with start and finish dots, as a small SVG image.

    The line is projected as a web map would draw it and fitted to the image,
    on a plain background: no map tiles are used (ADR-0004).

    Args:
        points: [latitude, longitude] pairs; at least two.
        color: The Activity Type's color, as a CSS color.

    Returns:
        The SVG document.
    """
    projected = [_mercator(lat, lon) for lat, lon in points]
    xs = [x for x, _ in projected]
    ys = [y for _, y in projected]
    span = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
    inner_w = THUMBNAIL_WIDTH - 2 * _THUMBNAIL_PADDING
    inner_h = THUMBNAIL_HEIGHT - 2 * _THUMBNAIL_PADDING
    scale = min(inner_w, inner_h) / span
    # Centre the line in the image.
    left = _THUMBNAIL_PADDING + (inner_w - (max(xs) - min(xs)) * scale) / 2
    top = _THUMBNAIL_PADDING + (inner_h - (max(ys) - min(ys)) * scale) / 2
    pixels = [(left + (x - min(xs)) * scale, top + (y - min(ys)) * scale) for x, y in projected]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in pixels)
    (start_x, start_y), (end_x, end_y) = pixels[0], pixels[-1]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{THUMBNAIL_WIDTH}" '
        f'height="{THUMBNAIL_HEIGHT}" viewBox="0 0 {THUMBNAIL_WIDTH} {THUMBNAIL_HEIGHT}">'
        f'<rect width="100%" height="100%" fill="#f4f4f5"/>'
        f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="3" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="{start_x:.1f}" cy="{start_y:.1f}" r="5" fill="#16a34a" '
        f'stroke="#ffffff" stroke-width="2"/>'
        f'<circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="5" fill="#dc2626" '
        f'stroke="#ffffff" stroke-width="2"/>'
        "</svg>"
    )


def _mercator(latitude: float, longitude: float) -> tuple[float, float]:
    # Web Mercator, with y growing downward as in an image.
    x = math.radians(longitude)
    y = -math.log(math.tan(math.pi / 4 + math.radians(latitude) / 2))
    return x, y
