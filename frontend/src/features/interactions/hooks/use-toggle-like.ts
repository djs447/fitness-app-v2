import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";
import { patchWorkoutInCache } from "@/features/workouts/hooks/patch-workout-in-cache";

import { interactionQueryKeys } from "./query-keys";

/**
 * Likes or unlikes a Workout (FR-INT-001). The button changes at once; the
 * server's answer then sets the true count, or a failure puts it back.
 */
export function useToggleLike(workoutId: number) {
  const queryClient = useQueryClient();

  function setLiked(isLiked: boolean, likeCount?: number) {
    patchWorkoutInCache(queryClient, workoutId, (workout) => ({
      ...workout,
      viewer_has_liked: isLiked,
      like_count:
        likeCount ?? Math.max(0, workout.like_count + (isLiked ? 1 : -1)),
    }));
  }

  return useMutation({
    mutationFn: async (isLiked: boolean) => {
      const params = { params: { path: { id: workoutId } } };
      const { data, response } = isLiked
        ? await api.PUT("/api/interactions/workouts/{id}/like/", params)
        : await api.DELETE("/api/interactions/workouts/{id}/like/", params);
      if (!data)
        throw new Error(
          `Could not change the Like (HTTP ${String(response.status)}).`,
        );
      return data;
    },
    onMutate: (isLiked) => {
      setLiked(isLiked);
    },
    onError: (_error, isLiked) => {
      setLiked(!isLiked);
    },
    onSuccess: async (state) => {
      setLiked(state.viewer_has_liked, state.like_count);
      await queryClient.invalidateQueries({
        queryKey: interactionQueryKeys.likers(workoutId),
      });
    },
  });
}
