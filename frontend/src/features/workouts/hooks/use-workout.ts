import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";

import { workoutQueryKeys } from "./query-keys";

/**
 * One Workout the viewer may see. `null` when the API answers 404, which it
 * also does for a Workout the viewer is not allowed to see (NFR-SEC-005).
 */
export function useWorkout(id: number) {
  return useQuery({
    queryKey: workoutQueryKeys.detail(id),
    queryFn: async () => fetchWorkout(id),
  });
}

async function fetchWorkout(id: number): Promise<Workout | null> {
  const { data, response } = await api.GET("/api/workouts/{id}/", {
    params: { path: { id } },
  });
  if (response.status === 404) return null;
  if (!data)
    throw new Error(
      `Could not load the Workout (HTTP ${String(response.status)}).`,
    );
  return data;
}

/**
 * A Workout's stored value for a Metric key, or null when it has none. Each
 * Metric key names the Workout field that holds it.
 */
export function metricValueOf(workout: Workout, key: string): number | null {
  return isMetricField(key) ? workout[key] : null;
}

/** Says whether a Metric key names one of the Workout's Metric fields. */
export function isMetricField(key: string): key is MetricField {
  return (METRIC_FIELDS as readonly string[]).includes(key);
}

/** The Workout fields that hold Metric values. A new Metric adds its field here. */
const METRIC_FIELDS = [
  "distance",
  "elevation_gain",
  "average_heart_rate",
  "max_heart_rate",
  "average_cadence",
  "max_speed",
] as const;

export type MetricField = (typeof METRIC_FIELDS)[number];
export type Workout = components["schemas"]["Workout"];
