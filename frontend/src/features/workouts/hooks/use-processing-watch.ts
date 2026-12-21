import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { api } from "@/api/client";

import { workoutQueryKeys } from "./query-keys";

/** How often, and for how long, a Processing upload is checked. */
const CHECK_EVERY_MS = 2000;
const STOP_AFTER_MS = 2 * 60 * 1000;

/**
 * Watches one Processing upload while its placeholder is on screen: every
 * 2 seconds, for at most 2 minutes, until it is Ready or Failed. Then the
 * Workout lists reload so the placeholder becomes its card (FR-WKT-001).
 * Nothing is checked once the placeholder leaves the screen.
 */
export function useProcessingWatch(workoutId: number) {
  const queryClient = useQueryClient();
  const [startedAt] = useState(() => Date.now());
  const watch = useQuery({
    queryKey: workoutQueryKeys.detail(workoutId),
    queryFn: async () => {
      const { data, response } = await api.GET("/api/workouts/{id}/", {
        params: { path: { id: workoutId } },
      });
      if (!data)
        throw new Error(
          `Could not check the upload (HTTP ${String(response.status)}).`,
        );
      return data;
    },
    refetchInterval: (query) =>
      query.state.data?.processing_status === "processing" &&
      Date.now() - startedAt < STOP_AFTER_MS
        ? CHECK_EVERY_MS
        : false,
    refetchOnWindowFocus: false,
  });
  const status = watch.data?.processing_status;

  useEffect(() => {
    if (status === undefined || status === "processing") return;
    void queryClient.invalidateQueries({ queryKey: workoutQueryKeys.lists });
  }, [status, queryClient]);
}
