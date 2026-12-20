import type { ReactElement } from "react";

import { Button } from "@/components/ui/button";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";

import { useActivityTypes } from "../hooks/use-activity-types";
import { useLoadMoreOnScroll } from "../hooks/use-load-more-on-scroll";
import { useWorkoutPages, type WorkoutList } from "../hooks/use-workout-pages";
import { WorkoutCard } from "./workout-card";

/**
 * A paged list of Workout Cards, the Feed or My Workouts, that extends itself
 * as the viewer nears its end (FR-FEED-004, FR-FEED-005).
 */
export function WorkoutCardList({ list, emptyState }: WorkoutCardListProps) {
  const { data: currentUser } = useCurrentUser();
  const activityTypes = useActivityTypes();
  const workouts = useWorkoutPages(list);
  const { hasNextPage, isFetchingNextPage, fetchNextPage } = workouts;
  const sentinel = useLoadMoreOnScroll(() => {
    if (!isFetchingNextPage) void fetchNextPage();
  }, hasNextPage);

  if (activityTypes.isError) throw activityTypes.error;
  if (workouts.isError) throw workouts.error;
  if (!workouts.data || !activityTypes.data || !currentUser)
    return <p role="status">Loading…</p>;

  const cards = workouts.data.pages.flatMap((page) => page.results);
  if (cards.length === 0) return emptyState;

  return (
    <>
      <ul className="flex flex-col gap-4">
        {cards.map((workout) => (
          <li key={workout.id}>
            <WorkoutCard
              workout={workout}
              activityTypes={activityTypes.data}
              units={currentUser.units}
            />
          </li>
        ))}
      </ul>
      {hasNextPage && (
        <div ref={sentinel} className="flex justify-center">
          <Button
            variant="outline"
            disabled={isFetchingNextPage}
            onClick={() => {
              void fetchNextPage();
            }}
          >
            {isFetchingNextPage ? "Loading…" : "Load more Workouts"}
          </Button>
        </div>
      )}
    </>
  );
}

interface WorkoutCardListProps {
  list: WorkoutList;
  /** Shown in place of the list when it holds no Workouts. */
  emptyState: ReactElement;
}
