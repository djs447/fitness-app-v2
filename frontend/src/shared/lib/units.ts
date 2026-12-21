import type { components } from "@/api/schema";

/**
 * The one place SI values from the API become the viewer's units, and typed
 * values become SI for the API (C-006, FR-MET-007). Components never convert
 * on their own.
 */

/** Metres in one of each unit a length can be entered or shown in. */
const METRES_PER_UNIT: Record<LengthUnit | ElevationUnit, number> = {
  m: 1,
  km: 1000,
  yd: 0.9144,
  mi: 1609.344,
  ft: 0.3048,
};

/** Converts a typed length into metres. */
export function toMetres(value: number, unit: LengthUnit | ElevationUnit) {
  return value * METRES_PER_UNIT[unit];
}

/** Converts metres into a display or entry unit. */
export function fromMetres(metres: number, unit: LengthUnit | ElevationUnit) {
  return metres / METRES_PER_UNIT[unit];
}

/** The unit Elevation Gain is entered and shown in for a unit system. */
export function elevationUnitFor(units: UnitSystem): ElevationUnit {
  return units === "imperial" ? "ft" : "m";
}

/** Splits seconds into whole hours, minutes and seconds. */
export function fromSeconds(totalSeconds: number): DurationParts {
  return {
    hours: Math.floor(totalSeconds / 3600),
    minutes: Math.floor((totalSeconds % 3600) / 60),
    seconds: Math.round(totalSeconds % 60),
  };
}

/** Joins hours, minutes and seconds into seconds. */
export function toSeconds({ hours, minutes, seconds }: DurationParts) {
  return hours * 3600 + minutes * 60 + seconds;
}

/** Shows a duration as h:mm:ss, or m:ss when under an hour. */
export function formatDuration(totalSeconds: number) {
  const { hours, minutes, seconds } = fromSeconds(totalSeconds);
  const ss = String(seconds).padStart(2, "0");
  if (hours === 0) return `${String(minutes)}:${ss}`;
  return `${String(hours)}:${String(minutes).padStart(2, "0")}:${ss}`;
}

/** Shows a distance in a unit: long units to two decimals, short ones whole. */
export function formatDistance(metres: number, unit: LengthUnit) {
  const digits = SHORT_UNITS.has(unit) ? 0 : 2;
  const number = new Intl.NumberFormat("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(fromMetres(metres, unit));
  return `${number} ${unit}`;
}

/** Shows Elevation Gain in metres or feet, by unit system. */
export function formatElevation(metres: number, units: UnitSystem) {
  const unit = elevationUnitFor(units);
  const number = new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 0,
  }).format(fromMetres(metres, unit));
  return `${number} ${unit}`;
}

/**
 * Shows pace as time per `paceDistance` units, e.g. "5:00 /km" for a Run or
 * "1:30 /100 m" for a Swim. Both come from the Activity Type definition.
 */
export function formatPace(
  seconds: number,
  metres: number,
  unit: LengthUnit,
  paceDistance: number,
) {
  const perStretch = seconds / (fromMetres(metres, unit) / paceDistance);
  const per = paceDistance === 1 ? unit : `${String(paceDistance)} ${unit}`;
  return `${formatDuration(perStretch)} /${per}`;
}

/** Shows speed per hour: km/h for metric units, mph for imperial ones. */
export function formatSpeed(seconds: number, metres: number, unit: LengthUnit) {
  const isImperial = IMPERIAL_UNITS.has(unit);
  const hourly =
    fromMetres(metres, isImperial ? "mi" : "km") / (seconds / 3600);
  const number = new Intl.NumberFormat("en-US", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  }).format(hourly);
  return `${number} ${isImperial ? "mph" : "km/h"}`;
}

/**
 * Shows one Metric's value by what it measures, the Metric's `kind` from the
 * Activity Type definition: lengths in the Activity Type's unit, elevation in
 * m or ft, heart rate in bpm, cadence in the type's cadence unit, and a speed
 * as pace or speed as the type shows it.
 */
export function formatMetric(
  kind: MetricKind,
  value: number,
  display: MetricDisplay,
) {
  return METRIC_FORMATTERS[kind](value, display);
}

const METRIC_FORMATTERS: Record<
  MetricKind,
  (value: number, display: MetricDisplay) => string
> = {
  length: (value, { lengthUnit }) => formatDistance(value, lengthUnit),
  elevation: (value, { units }) => formatElevation(value, units),
  heart_rate: (value) => `${String(Math.round(value))} bpm`,
  cadence: (value, { cadenceUnit }) =>
    `${String(Math.round(value))} ${cadenceUnit}`,
  // A speed in m/s is that many metres in one second.
  speed: (value, { lengthUnit, speedDisplay, paceDistance }) =>
    speedDisplay === "pace"
      ? formatPace(1, value, lengthUnit, paceDistance)
      : formatSpeed(1, value, lengthUnit),
};

/** How the viewer's Activity Type shows Metrics, from its definition and their units. */
export interface MetricDisplay {
  lengthUnit: LengthUnit;
  units: UnitSystem;
  cadenceUnit: string;
  speedDisplay: SpeedDisplay;
  paceDistance: number;
}

const SHORT_UNITS: ReadonlySet<LengthUnit> = new Set(["m", "yd"]);
const IMPERIAL_UNITS: ReadonlySet<LengthUnit> = new Set(["mi", "yd"]);

export type LengthUnit = components["schemas"]["LengthUnitEnum"];
export type UnitSystem = components["schemas"]["UnitSystemEnum"];
export type MetricKind = components["schemas"]["MetricKindEnum"];
export type SpeedDisplay = components["schemas"]["SpeedDisplayEnum"];
export type ElevationUnit = "m" | "ft";

export interface DurationParts {
  hours: number;
  minutes: number;
  seconds: number;
}
