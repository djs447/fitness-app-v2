import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";

import { workoutQueryKeys } from "./query-keys";

/** Deletes one of the signed-in User's Workouts (FR-WKT-026). */
export function useDeleteWorkout(workoutId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const { response } = await api.DELETE("/api/workouts/{id}/", {
        params: { path: { id: workoutId } },
      });
      if (!response.ok)
        throw new Error(
          `Could not delete the Workout (HTTP ${String(response.status)}).`,
        );
    },
    onSuccess: async () => {
      queryClient.removeQueries({
        queryKey: workoutQueryKeys.detail(workoutId),
      });
      await queryClient.invalidateQueries({ queryKey: workoutQueryKeys.lists });
    },
  });
}
