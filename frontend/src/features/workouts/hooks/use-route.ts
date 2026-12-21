import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";

import { workoutQueryKeys } from "./query-keys";

/** A Workout's Route, for its map (FR-MET-005). Asked for only when one is shown. */
export function useRoute(workoutId: number) {
  return useQuery({
    queryKey: [...workoutQueryKeys.detail(workoutId), "route"],
    queryFn: async () => {
      const { data, response } = await api.GET("/api/workouts/{id}/route/", {
        params: { path: { id: workoutId } },
      });
      if (!data)
        throw new Error(
          `Could not load the Route (HTTP ${String(response.status)}).`,
        );
      return data.points;
    },
  });
}
