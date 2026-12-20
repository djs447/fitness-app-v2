import { FeedColumns } from "@/shared/components/feed-columns";
import { PageNotice } from "@/shared/components/page-notice";

import { EnterWorkoutPrompt } from "../components/enter-workout-prompt";
import { WorkoutCardList } from "../components/workout-card-list";

/**
 * My Workouts: the signed-in User's own Workout Cards, newest first, extended
 * as the viewer scrolls (FR-FEED-008, FR-FEED-004).
 */
export function MyWorkoutsPage() {
  return (
    <FeedColumns title="My Workouts">
      <PageNotice />
      <WorkoutCardList
        list="mine"
        emptyState={<EnterWorkoutPrompt message="You have no Workouts yet." />}
      />
    </FeedColumns>
  );
}
