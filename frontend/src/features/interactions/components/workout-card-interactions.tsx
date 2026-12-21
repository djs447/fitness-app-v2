import { MessageCircle } from "lucide-react";
import { useId, useState } from "react";
import { Link } from "react-router";

import { Button } from "@/components/ui/button";
import type { Workout } from "@/features/workouts/hooks/use-workout";

import { useLatestComments } from "../hooks/use-comments";
import { CommentForm } from "./comment-form";
import { CommentItem } from "./comment-item";
import { countOf } from "./counts";
import { LikeButton } from "./like-button";
import { LikersDialog } from "./likers-dialog";

/**
 * A Workout Card's last row: Like, Comment, the Comment count and the Like
 * count. Comment opens the latest Comments under the card, with a box to
 * add one and a link to all of them on the Workout page (FR-FEED-005).
 */
export function WorkoutCardInteractions({ workout }: { workout: Workout }) {
  const [isOpen, setIsOpen] = useState(false);
  const panelId = useId();

  return (
    <div className="flex flex-col gap-3 border-t pt-2">
      <div className="flex flex-wrap items-center gap-1">
        <LikeButton workoutId={workout.id} isLiked={workout.viewer_has_liked} />
        <Button
          variant="ghost"
          size="sm"
          aria-expanded={isOpen}
          aria-controls={panelId}
          onClick={() => {
            setIsOpen(!isOpen);
          }}
        >
          <MessageCircle aria-hidden="true" />
          Comment
        </Button>
        <span className="ml-auto text-sm text-muted-foreground">
          {countOf(workout.comment_count, "Comment")}
        </span>
        <LikersDialog workoutId={workout.id} likeCount={workout.like_count} />
      </div>
      <div id={panelId} hidden={!isOpen}>
        {isOpen && <LatestComments workout={workout} />}
      </div>
    </div>
  );
}

function LatestComments({ workout }: { workout: Workout }) {
  const latest = useLatestComments(workout.id, true);

  return (
    <div className="flex flex-col gap-3">
      {latest.isError && <p role="alert">Could not load Comments.</p>}
      {latest.isPending && <p role="status">Loading Comments…</p>}
      {latest.data && latest.data.length > 0 && (
        <ul className="flex flex-col gap-3">
          {latest.data.map((comment) => (
            <CommentItem
              key={comment.id}
              comment={comment}
              workoutId={workout.id}
            />
          ))}
        </ul>
      )}
      {latest.data && workout.comment_count > latest.data.length && (
        <Link
          to={`/workouts/${String(workout.id)}`}
          className="text-sm font-medium hover:underline"
        >
          View all {countOf(workout.comment_count, "Comment")}
        </Link>
      )}
      <CommentForm
        workoutId={workout.id}
        allowComments={workout.allow_comments}
      />
    </div>
  );
}
