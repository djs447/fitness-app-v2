import { Link } from "react-router";

import { Button } from "@/components/ui/button";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { FeedColumns } from "@/shared/components/feed-columns";
import { PageNotice } from "@/shared/components/page-notice";

import { WorkoutCard } from "../components/workout-card";
import { useActivityTypes } from "../hooks/use-activity-types";
import { useLoadMoreOnScroll } from "../hooks/use-load-more-on-scroll";
import { useMyWorkouts } from "../hooks/use-my-workouts";

/**
 * My Workouts: the signed-in User's own Workout Cards, newest first, extended
 * as the viewer scrolls (FR-FEED-008, FR-FEED-004).
 */
export function MyWorkoutsPage() {
  const { data: currentUser } = useCurrentUser();
  const activityTypes = useActivityTypes();
  const workouts = useMyWorkouts();
  const { hasNextPage, isFetchingNextPage, fetchNextPage } = workouts;
  const sentinel = useLoadMoreOnScroll(() => {
    if (!isFetchingNextPage) void fetchNextPage();
  }, hasNextPage);

  if (activityTypes.isError) throw activityTypes.error;
  if (workouts.isError) throw workouts.error;

  const cards = workouts.data?.pages.flatMap((page) => page.results) ?? [];

  return (
    <FeedColumns title="My Workouts">
      <PageNotice />
      {!workouts.data || !activityTypes.data || !currentUser ? (
        <p role="status">Loading…</p>
      ) : cards.length === 0 ? (
        <div className="flex flex-col items-start gap-3 rounded-xl border p-6">
          <p>You have no Workouts yet.</p>
          <Button asChild>
            <Link to="/workouts/new">Enter a Workout</Link>
          </Button>
        </div>
      ) : (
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
      )}
    </FeedColumns>
  );
}
