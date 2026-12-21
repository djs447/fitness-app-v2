import { useInfiniteQuery, useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";
import { cursorOf } from "@/shared/lib/cursor";

import { interactionQueryKeys } from "./query-keys";

export type Comment = components["schemas"]["Comment"];

/** All of a Workout's Comments, oldest first, 20 at a time (FR-INT-004). */
export function useComments(workoutId: number) {
  return useInfiniteQuery({
    queryKey: interactionQueryKeys.allComments(workoutId),
    queryFn: async ({ pageParam }) => fetchPage(workoutId, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => cursorOf(lastPage.next),
  });
}

/**
 * A Workout's latest three Comments, oldest of them first, for its Workout
 * Card (FR-FEED-005). Waits until the card's Comments are opened.
 */
export function useLatestComments(workoutId: number, isEnabled: boolean) {
  return useQuery({
    queryKey: interactionQueryKeys.latestComments(workoutId),
    queryFn: async () => {
      const { data, response } = await api.GET(
        "/api/interactions/workouts/{id}/comments/latest/",
        { params: { path: { id: workoutId } } },
      );
      if (!data)
        throw new Error(
          `Could not load Comments (HTTP ${String(response.status)}).`,
        );
      return data;
    },
    enabled: isEnabled,
  });
}

async function fetchPage(workoutId: number, cursor: string | undefined) {
  const { data, response } = await api.GET(
    "/api/interactions/workouts/{id}/comments/",
    { params: { path: { id: workoutId }, query: cursor ? { cursor } : {} } },
  );
  if (!data)
    throw new Error(
      `Could not load Comments (HTTP ${String(response.status)}).`,
    );
  return data;
}
