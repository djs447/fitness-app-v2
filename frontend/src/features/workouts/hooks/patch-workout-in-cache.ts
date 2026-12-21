import type { InfiniteData, QueryClient } from "@tanstack/react-query";

import type { components } from "@/api/schema";

import { workoutQueryKeys } from "./query-keys";
import type { Workout } from "./use-workout";

/**
 * Changes one Workout wherever the cache holds it: its Workout page and every
 * paged list, the Feed and My Workouts. Used for small changes such as a new
 * Like count, so no list has to be fetched again page by page.
 */
export function patchWorkoutInCache(
  queryClient: QueryClient,
  workoutId: number,
  patch: (workout: Workout) => Workout,
) {
  queryClient.setQueryData<Workout | null>(
    workoutQueryKeys.detail(workoutId),
    (workout) => workout && patch(workout),
  );
  queryClient.setQueriesData<InfiniteData<WorkoutPage>>(
    { queryKey: workoutQueryKeys.lists },
    (pages) =>
      pages && {
        ...pages,
        pages: pages.pages.map((page) => ({
          ...page,
          results: page.results.map((workout) =>
            workout.id === workoutId ? patch(workout) : workout,
          ),
        })),
      },
  );
}

type WorkoutPage = components["schemas"]["PaginatedWorkoutList"];
