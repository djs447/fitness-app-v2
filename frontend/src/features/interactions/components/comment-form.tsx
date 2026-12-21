import { type SubmitEvent, useId, useState } from "react";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

import { useAddComment } from "../hooks/use-comment-changes";
import { COMMENT_MAX_LENGTH, commentSchema } from "../validation/comment";

/**
 * The box for adding a Comment (FR-INT-003), or a note in its place when the
 * owner has turned comments off (FR-INT-006).
 */
export function CommentForm({ workoutId, allowComments }: CommentFormProps) {
  const add = useAddComment(workoutId);
  const [error, setError] = useState<string | null>(null);
  const fieldId = useId();
  const errorId = useId();

  if (!allowComments)
    return (
      <p className="text-sm text-muted-foreground">
        Comments are turned off for this Workout.
      </p>
    );

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const result = commentSchema.safeParse(new FormData(form).get("body"));
    if (!result.success) {
      setError(result.error.issues[0]?.message ?? "Check the Comment.");
      return;
    }
    setError(null);
    add.mutate(result.data, {
      onSuccess: () => {
        form.reset();
      },
      onError: (failure) => {
        setError(failure.message);
      },
    });
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-2" noValidate>
      <Label htmlFor={fieldId}>Add a Comment</Label>
      <Textarea
        id={fieldId}
        name="body"
        rows={2}
        maxLength={COMMENT_MAX_LENGTH}
        aria-invalid={error !== null}
        aria-describedby={error ? errorId : undefined}
      />
      {error && (
        <p id={errorId} role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <div>
        <Button type="submit" size="sm" disabled={add.isPending}>
          Post
        </Button>
      </div>
    </form>
  );
}

interface CommentFormProps {
  workoutId: number;
  allowComments: boolean;
}
