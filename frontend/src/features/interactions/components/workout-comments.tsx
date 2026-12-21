import { useId } from "react";

import { Button } from "@/components/ui/button";
import type { Workout } from "@/features/workouts/hooks/use-workout";

import { useComments } from "../hooks/use-comments";
import { CommentForm } from "./comment-form";
import { CommentItem } from "./comment-item";
import { countOf } from "./counts";

/**
 * The Workout page's Comments: all of them, oldest first, 20 at a time, and
 * the box to add one (FR-INT-003, FR-INT-004).
 */
export function WorkoutComments({ workout }: { workout: Workout }) {
  const headingId = useId();
  const comments = useComments(workout.id);

  return (
    <section aria-labelledby={headingId} className="flex flex-col gap-3">
      <h2 id={headingId} className="text-lg font-semibold">
        {countOf(workout.comment_count, "Comment")}
      </h2>
      {comments.isError && <p role="alert">Could not load Comments.</p>}
      {comments.isPending && <p role="status">Loading Comments…</p>}
      {comments.data && (
        <ul className="flex flex-col gap-3">
          {comments.data.pages
            .flatMap((page) => page.results)
            .map((comment) => (
              <CommentItem
                key={comment.id}
                comment={comment}
                workoutId={workout.id}
              />
            ))}
        </ul>
      )}
      {comments.hasNextPage && (
        <div>
          <Button
            variant="outline"
            size="sm"
            disabled={comments.isFetchingNextPage}
            onClick={() => {
              void comments.fetchNextPage();
            }}
          >
            Show more Comments
          </Button>
        </div>
      )}
      <CommentForm
        workoutId={workout.id}
        allowComments={workout.allow_comments}
      />
    </section>
  );
}
