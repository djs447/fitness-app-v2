import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";

import { workoutQueryKeys } from "./query-keys";

export type MetricSeries = components["schemas"]["MetricSeries"];

/**
 * A FIT Upload's Metrics over time, for its charts (FR-MET-004). `null` when
 * the Workout has none, as a file without records does.
 */
export function useMetricSeries(workoutId: number) {
  return useQuery({
    queryKey: [...workoutQueryKeys.detail(workoutId), "metric-series"],
    queryFn: async (): Promise<MetricSeries | null> => {
      const { data, response } = await api.GET(
        "/api/workouts/{id}/metric-series/",
        { params: { path: { id: workoutId } } },
      );
      if (response.status === 404) return null;
      if (!data)
        throw new Error(
          `Could not load the charts (HTTP ${String(response.status)}).`,
        );
      return data;
    },
  });
}
