import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";

import type { Visibility } from "../components/visibility-field";
import { workoutQueryKeys } from "./query-keys";

/**
 * Saves the owner's changes to a FIT Upload: never its recorded data
 * (FR-WKT-023, FR-WKT-024).
 */
export function useEditFitUpload(workoutId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (changes: FitUploadChanges) => {
      const { data, response } = await api.PATCH("/api/workouts/{id}/", {
        params: { path: { id: workoutId } },
        body: changes,
      });
      if (!data)
        throw new Error(
          `Could not save the Workout (HTTP ${String(response.status)}).`,
        );
      return data;
    },
    onSuccess: async (workout) => {
      queryClient.setQueryData(workoutQueryKeys.detail(workout.id), workout);
      await queryClient.invalidateQueries({ queryKey: workoutQueryKeys.lists });
    },
  });
}

export interface FitUploadChanges {
  title: string;
  description: string;
  visibility: Visibility;
  allow_comments: boolean;
  hide_route: boolean;
}
