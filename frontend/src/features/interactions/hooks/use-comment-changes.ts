import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";
import { patchWorkoutInCache } from "@/features/workouts/hooks/patch-workout-in-cache";

import { interactionQueryKeys } from "./query-keys";

/**
 * Adds a Comment to a Workout (FR-INT-003). The server checks the text
 * again and whether comments are on; its reason comes back as the error.
 */
export function useAddComment(workoutId: number) {
  const refresh = useCommentRefresh(workoutId);

  return useMutation({
    mutationFn: async (body: string) => {
      const { data, error, response } = await api.POST(
        "/api/interactions/workouts/{id}/comments/",
        { params: { path: { id: workoutId } }, body: { body } },
      );
      if (data) return data;
      throw new Error(
        reasonOf(error) ??
          `Could not post the Comment (HTTP ${String(response.status)}).`,
      );
    },
    onSuccess: async () => refresh(1),
  });
}

/** Deletes a Comment, by its author or the Workout's owner (FR-INT-005). */
export function useDeleteComment(workoutId: number) {
  const refresh = useCommentRefresh(workoutId);

  return useMutation({
    mutationFn: async (commentId: number) => {
      const { response } = await api.DELETE(
        "/api/interactions/comments/{id}/",
        { params: { path: { id: commentId } } },
      );
      if (!response.ok)
        throw new Error(
          `Could not delete the Comment (HTTP ${String(response.status)}).`,
        );
    },
    onSuccess: async () => refresh(-1),
  });
}

/** Moves the Workout's Comment count and reloads its Comment lists. */
function useCommentRefresh(workoutId: number) {
  const queryClient = useQueryClient();

  return async (change: number) => {
    patchWorkoutInCache(queryClient, workoutId, (workout) => ({
      ...workout,
      comment_count: Math.max(0, workout.comment_count + change),
    }));
    await queryClient.invalidateQueries({
      queryKey: interactionQueryKeys.comments(workoutId),
    });
  };
}

function reasonOf(error: unknown): string | undefined {
  if (typeof error !== "object" || error === null) return undefined;
  if ("detail" in error && typeof error.detail === "string")
    return error.detail;
  if ("body" in error && Array.isArray(error.body)) {
    const [first] = error.body as unknown[];
    if (typeof first === "string") return first;
  }
  return undefined;
}
