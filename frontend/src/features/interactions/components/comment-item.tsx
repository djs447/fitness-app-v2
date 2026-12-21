import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { UserAvatar } from "@/shared/components/user-avatar";
import { nameOf } from "@/shared/lib/names";
import { formatCommentTime } from "@/shared/lib/time";

import type { Comment } from "../hooks/use-comments";
import { useDeleteComment } from "../hooks/use-comment-changes";

/**
 * One Comment with its author's name, avatar and time (FR-INT-004). Its
 * author and the Workout's owner can delete it after confirming (FR-INT-005).
 * The text is shown as text, never as HTML.
 */
export function CommentItem({ comment, workoutId }: CommentItemProps) {
  const name = nameOf(comment.author);

  return (
    <li className="flex gap-3">
      <UserAvatar name={name} className="size-8" />
      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
        <div className="flex flex-wrap items-baseline gap-x-2">
          <span className="text-sm font-medium">{name}</span>
          <time
            dateTime={comment.created_at}
            className="text-xs text-muted-foreground"
          >
            {formatCommentTime(comment.created_at)}
          </time>
        </div>
        <p className="text-sm break-words whitespace-pre-line">
          {comment.body}
        </p>
      </div>
      {comment.can_delete && (
        <DeleteCommentButton commentId={comment.id} workoutId={workoutId} />
      )}
    </li>
  );
}

function DeleteCommentButton({
  commentId,
  workoutId,
}: {
  commentId: number;
  workoutId: number;
}) {
  const remove = useDeleteComment(workoutId);

  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button
          variant="ghost"
          size="sm"
          aria-label="Delete Comment"
          disabled={remove.isPending}
        >
          Delete
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete this Comment?</AlertDialogTitle>
          <AlertDialogDescription>
            This cannot be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Keep it</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            onClick={() => {
              remove.mutate(commentId);
            }}
          >
            Delete it
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

interface CommentItemProps {
  comment: Comment;
  workoutId: number;
}
