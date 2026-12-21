import { useReducer, useState } from "react";

import type { components } from "@/api/schema";
import { nowInZone, toMinuteInput } from "@/shared/lib/time";
import {
  elevationUnitFor,
  fromMetres,
  fromSeconds,
  toMetres,
  toSeconds,
  type LengthUnit,
  type MetricKind,
  type UnitSystem,
} from "@/shared/lib/units";

import {
  validateManualEntry,
  type FieldErrors,
  type ManualEntryValues,
} from "../validation/manual-entry";
import type { ActivityType, ActivityTypes } from "./use-activity-types";
import type { ManualEntryRequest } from "./use-save-workout";
import { isMetricField, metricValueOf, type Workout } from "./use-workout";

/**
 * The Manual Entry form's state (FR-WKT-010, FR-WKT-023). Which Metric fields
 * show, and in which units, comes from the chosen Activity Type's definition:
 * a Metric shows when the type takes it and can be typed in, and not when it
 * is hidden for an Indoor Workout.
 */
export function useManualEntryForm({
  activityTypes,
  units,
  timeZone,
  workout,
  defaultVisibility,
}: ManualEntryFormOptions) {
  const [form, dispatch] = useReducer(reduce, undefined, (): FormState =>
    workout
      ? stateFromWorkout(workout, activityTypes, units)
      : blankState(activityTypes, units, timeZone, defaultVisibility),
  );
  const [errors, setErrors] = useState<FieldErrors>({});

  const activityType = activityTypes.byKey.get(form.values.activityType);
  const metrics =
    activityType?.metrics.filter(
      (metric) =>
        metric.manual_entry && !(form.indoor && metric.hidden_when_indoor),
    ) ?? [];

  return {
    form,
    activityType,
    /** The Metric fields to show, in the Activity Type's order. */
    metrics,
    elevationUnit: elevationUnitFor(units),
    errors,
    chooseActivityType: (key: string) => {
      const chosen = activityTypes.byKey.get(key);
      if (chosen)
        dispatch({ type: "activityType", activityType: chosen, units });
    },
    setValue: (field: TextField, value: string) => {
      dispatch({ type: "value", field, value });
    },
    setMetric: (key: string, value: string) => {
      dispatch({ type: "metric", key, value });
    },
    setLengthUnit: (unit: LengthUnit) => {
      dispatch({ type: "lengthUnit", unit });
    },
    setFlag: (flag: FlagField, value: boolean) => {
      dispatch({ type: "flag", flag, value });
    },
    setVisibility: (visibility: Visibility) => {
      dispatch({ type: "visibility", visibility });
    },
    /** Checks the form; returns the request body, or null and shows why not. */
    toRequest: (): ManualEntryRequest | null => {
      const found = validateManualEntry(form.values, nowInZone(timeZone));
      setErrors(found);
      if (Object.keys(found).length > 0 || !activityType) return null;
      return buildRequest(form, activityType, metrics, units, timeZone);
    },
  };
}

function reduce(state: FormState, action: FormAction): FormState {
  switch (action.type) {
    case "activityType":
      return {
        ...state,
        values: { ...state.values, activityType: action.activityType.key },
        // Each Activity Type starts distance in its own unit, e.g. m for a Swim.
        lengthUnit: action.activityType.distance_units[action.units],
      };
    case "value":
      return {
        ...state,
        values: { ...state.values, [action.field]: action.value },
      };
    case "metric":
      return {
        ...state,
        values: {
          ...state.values,
          metrics: { ...state.values.metrics, [action.key]: action.value },
        },
      };
    case "lengthUnit":
      return { ...state, lengthUnit: action.unit };
    case "flag":
      return { ...state, [action.flag]: action.value };
    case "visibility":
      return { ...state, visibility: action.visibility };
  }
}

function blankState(
  activityTypes: ActivityTypes,
  units: UnitSystem,
  timeZone: string,
  visibility: Visibility,
): FormState {
  const first = activityTypes.list[0];
  return {
    values: {
      activityType: first?.key ?? "",
      otherLabel: "",
      title: "",
      description: "",
      startLocal: nowInZone(timeZone),
      hours: "",
      minutes: "",
      seconds: "",
      metrics: {},
      location: "",
    },
    lengthUnit: first?.distance_units[units] ?? "km",
    indoor: false,
    allowComments: true,
    visibility,
  };
}

function stateFromWorkout(
  workout: Workout,
  activityTypes: ActivityTypes,
  units: UnitSystem,
): FormState {
  const activityType = activityTypes.byKey.get(workout.activity_type ?? "");
  const lengthUnit = activityType?.distance_units[units] ?? "km";
  const duration = fromSeconds(workout.duration ?? 0);
  const metrics: Record<string, string> = {};
  for (const metric of activityType?.metrics ?? []) {
    const stored = metricValueOf(workout, metric.key);
    if (stored !== null)
      metrics[metric.key] = String(
        fromStored(metric.kind, stored, lengthUnit, units),
      );
  }
  return {
    values: {
      activityType: workout.activity_type ?? "",
      otherLabel: workout.other_label,
      title: workout.title,
      description: workout.description,
      startLocal: workout.start_local ? toMinuteInput(workout.start_local) : "",
      hours: String(duration.hours),
      minutes: String(duration.minutes),
      seconds: String(duration.seconds),
      metrics,
      location: workout.location,
    },
    lengthUnit,
    indoor: workout.indoor,
    allowComments: workout.allow_comments,
    visibility: workout.visibility,
  };
}

function buildRequest(
  form: FormState,
  activityType: ActivityType,
  shownMetrics: readonly Metric[],
  units: UnitSystem,
  timeZone: string,
): ManualEntryRequest {
  const { values } = form;
  // Metrics not shown are sent empty, so switching to a Swim clears a Run's climb.
  const metricValues: Record<ManualMetricField, number | null> = {
    ...MANUAL_METRIC_DEFAULTS,
  };
  for (const metric of shownMetrics) {
    const typed = values.metrics[metric.key] ?? "";
    if (typed !== "" && isManualMetricField(metric.key))
      metricValues[metric.key] = toStored(
        metric.kind,
        Number(typed),
        form.lengthUnit,
        units,
      );
  }
  return {
    activity_type: activityType.key,
    other_label: activityType.takes_label ? values.otherLabel.trim() : "",
    title: values.title.trim(),
    description: values.description,
    start_local: values.startLocal,
    time_zone: timeZone,
    duration: toSeconds({
      hours: Number(values.hours),
      minutes: Number(values.minutes),
      seconds: Number(values.seconds),
    }),
    ...metricValues,
    indoor: form.indoor,
    visibility: form.visibility,
    allow_comments: form.allowComments,
    location: values.location.trim(),
  };
}

/** Whether a Metric key is one a Manual Entry can carry. */
function isManualMetricField(key: string): key is ManualMetricField {
  return isMetricField(key) && key in MANUAL_METRIC_DEFAULTS;
}

// The Metrics a Manual Entry can carry; the rest are only read from .FIT files.
const MANUAL_METRIC_DEFAULTS = {
  distance: null,
  elevation_gain: null,
  average_heart_rate: null,
} as const;

type ManualMetricField = keyof typeof MANUAL_METRIC_DEFAULTS;

/** Typed value to stored SI value, by what the Metric measures. */
function toStored(
  kind: MetricKind,
  value: number,
  lengthUnit: LengthUnit,
  units: UnitSystem,
) {
  if (kind === "length") return toMetres(value, lengthUnit);
  if (kind === "elevation") return toMetres(value, elevationUnitFor(units));
  return Math.round(value);
}

/** Stored SI value to the number shown in the form, by what the Metric measures. */
function fromStored(
  kind: MetricKind,
  value: number,
  lengthUnit: LengthUnit,
  units: UnitSystem,
) {
  if (kind === "length") return round(fromMetres(value, lengthUnit), 2);
  if (kind === "elevation")
    return round(fromMetres(value, elevationUnitFor(units)), 1);
  return value;
}

function round(value: number, digits: number) {
  return Number(value.toFixed(digits));
}

type Metric = components["schemas"]["Metric"];
type Visibility = components["schemas"]["VisibilityEnum"];
type TextField = Exclude<keyof ManualEntryValues, "metrics" | "activityType">;
type FlagField = "indoor" | "allowComments";

type FormAction =
  | { type: "activityType"; activityType: ActivityType; units: UnitSystem }
  | { type: "value"; field: TextField; value: string }
  | { type: "metric"; key: string; value: string }
  | { type: "lengthUnit"; unit: LengthUnit }
  | { type: "flag"; flag: FlagField; value: boolean }
  | { type: "visibility"; visibility: Visibility };

export interface FormState {
  values: ManualEntryValues;
  lengthUnit: LengthUnit;
  indoor: boolean;
  allowComments: boolean;
  visibility: Visibility;
}

interface ManualEntryFormOptions {
  activityTypes: ActivityTypes;
  units: UnitSystem;
  /** The Workout's zone: the browser's for a new one, its own when editing. */
  timeZone: string;
  /** The Workout being edited; absent for a new one. */
  workout?: Workout;
  defaultVisibility: Visibility;
}
