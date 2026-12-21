import { EnterWorkoutPrompt } from "@/features/workouts/components/enter-workout-prompt";
import { WorkoutCardList } from "@/features/workouts/components/workout-card-list";
import { FeedColumns } from "@/shared/components/feed-columns";
import { PageNotice } from "@/shared/components/page-notice";

/**
 * The Feed, where a signed-in User lands: their own Workouts and those of the
 * Users they follow, newest first, extended as the viewer scrolls
 * (FR-FEED-002, FR-FEED-003, FR-FEED-004).
 */
export function FeedPage() {
  return (
    <FeedColumns title="Feed">
      <PageNotice />
      <WorkoutCardList
        list="feed"
        emptyState={
          <EnterWorkoutPrompt message="Your Feed is empty. Workouts you enter, and those of the people you follow, appear here." />
        }
      />
    </FeedColumns>
  );
}
