import { useInfiniteQuery } from "@tanstack/react-query";

import { api } from "@/api/client";

import { workoutQueryKeys } from "./query-keys";

/**
 * My Workouts, 20 at a time, newest first (FR-FEED-004, FR-FEED-008). Each
 * page's `next` link carries the cursor for the page after it.
 */
export function useMyWorkouts() {
  return useInfiniteQuery({
    queryKey: workoutQueryKeys.mine,
    queryFn: async ({ pageParam }) => fetchPage(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => cursorOf(lastPage.next),
  });
}

async function fetchPage(cursor: string | undefined) {
  const { data, response } = await api.GET("/api/workouts/mine/", {
    params: { query: cursor ? { cursor } : {} },
  });
  if (!data)
    throw new Error(
      `Could not load My Workouts (HTTP ${String(response.status)}).`,
    );
  return data;
}

function cursorOf(next: string | null | undefined) {
  if (!next) return undefined;
  return new URL(next, location.origin).searchParams.get("cursor") ?? undefined;
}
