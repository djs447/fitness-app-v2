/**
 * Workout times. Each Workout is shown in its own IANA time zone, never the
 * browser's (FR-MET-008, FR-WKT-021).
 */

/** The browser's IANA time zone, which a new Manual Entry takes as its own. */
export function browserTimeZone() {
  return Intl.DateTimeFormat().resolvedOptions().timeZone;
}

/**
 * The current wall-clock time in a zone, in the `YYYY-MM-DDTHH:mm` form a
 * datetime-local input uses. Strings in this form compare in time order.
 */
export function nowInZone(timeZone: string, now: Date = new Date()) {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(now);
  function part(type: Intl.DateTimeFormatPartTypes) {
    return parts.find((p) => p.type === type)?.value ?? "00";
  }
  return `${part("year")}-${part("month")}-${part("day")}T${part("hour")}:${part("minute")}`;
}

/** Trims an API local time such as `2026-07-04T07:30:00` to the input's minutes. */
export function toMinuteInput(local: string) {
  return local.slice(0, 16);
}

/** Shows a Workout's start, e.g. "Jul 4, 2026, 7:30 AM", in the Workout's zone. */
export function formatWorkoutStart(startTime: string, timeZone: string) {
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone,
  }).format(new Date(startTime));
}

/**
 * Shows when a Comment was written, e.g. "Jul 4, 2026, 9:00 AM". A Comment
 * belongs to no Workout's zone, so it is shown in the viewer's own.
 */
export function formatCommentTime(createdAt: string) {
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(createdAt));
}
