import { useInfiniteQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import { cursorOf } from "@/shared/lib/cursor";

import { interactionQueryKeys } from "./query-keys";

/** Who Liked a Workout, newest first, 20 at a time (FR-INT-002). */
export function useLikers(workoutId: number, isEnabled: boolean) {
  return useInfiniteQuery({
    queryKey: interactionQueryKeys.likers(workoutId),
    queryFn: async ({ pageParam }) => fetchPage(workoutId, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => cursorOf(lastPage.next),
    enabled: isEnabled,
  });
}

async function fetchPage(workoutId: number, cursor: string | undefined) {
  const { data, response } = await api.GET(
    "/api/interactions/workouts/{id}/likes/",
    { params: { path: { id: workoutId }, query: cursor ? { cursor } : {} } },
  );
  if (!data)
    throw new Error(
      `Could not load who Liked this Workout (HTTP ${String(response.status)}).`,
    );
  return data;
}
