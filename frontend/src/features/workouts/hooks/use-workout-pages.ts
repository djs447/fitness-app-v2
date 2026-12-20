import { useInfiniteQuery } from "@tanstack/react-query";

import { api } from "@/api/client";

import { workoutQueryKeys } from "./query-keys";

/** The paged Workout lists the API serves, by the name they go by in the UI. */
const WORKOUT_LISTS = {
  feed: { path: "/api/workouts/feed/", name: "the Feed" },
  mine: { path: "/api/workouts/mine/", name: "My Workouts" },
} as const;

export type WorkoutList = keyof typeof WORKOUT_LISTS;

/**
 * One paged Workout list, the Feed or My Workouts, 20 at a time, newest first
 * (FR-FEED-002, FR-FEED-004, FR-FEED-008). Each page's `next` link carries
 * the cursor for the page after it.
 */
export function useWorkoutPages(list: WorkoutList) {
  return useInfiniteQuery({
    queryKey: workoutQueryKeys[list],
    queryFn: async ({ pageParam }) => fetchPage(list, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => cursorOf(lastPage.next),
  });
}

async function fetchPage(list: WorkoutList, cursor: string | undefined) {
  const { path, name } = WORKOUT_LISTS[list];
  const { data, response } = await api.GET(path, {
    params: { query: cursor ? { cursor } : {} },
  });
  if (!data)
    throw new Error(
      `Could not load ${name} (HTTP ${String(response.status)}).`,
    );
  return data;
}

function cursorOf(next: string | null | undefined) {
  if (!next) return undefined;
  return new URL(next, location.origin).searchParams.get("cursor") ?? undefined;
}
