import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";

import { workoutQueryKeys } from "./query-keys";

/**
 * Saves a Manual Entry: creates one, or with `workoutId` edits it
 * (FR-WKT-010, FR-WKT-023). The server checks everything again; its
 * per-field reasons come back on WorkoutSaveError.
 */
export function useSaveWorkout(workoutId?: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (body: ManualEntryRequest) => {
      const { data, error, response } =
        workoutId === undefined
          ? await api.POST("/api/workouts/", { body })
          : await api.PATCH("/api/workouts/{id}/", {
              params: { path: { id: workoutId } },
              body,
            });
      if (data) return data;
      throw new WorkoutSaveError(
        response.status === 400 ? fieldErrorsOf(error) : {},
      );
    },
    onSuccess: async (workout) => {
      queryClient.setQueryData(workoutQueryKeys.detail(workout.id), workout);
      await queryClient.invalidateQueries({ queryKey: workoutQueryKeys.lists });
    },
  });
}

/** Why the server refused a Workout: messages keyed by API field name. */
export class WorkoutSaveError extends Error {
  readonly fieldErrors: Readonly<Record<string, string>>;

  constructor(fieldErrors: Record<string, string>) {
    super("The Workout could not be saved.");
    this.name = "WorkoutSaveError";
    this.fieldErrors = fieldErrors;
  }
}

/** True when saving failed for a reason the form cannot point at a field for. */
export function hasUnexpectedError(error: Error | null) {
  if (!error) return false;
  return (
    !(error instanceof WorkoutSaveError) ||
    Object.keys(error.fieldErrors).length === 0
  );
}

function fieldErrorsOf(error: unknown): Record<string, string> {
  if (typeof error !== "object" || error === null) return {};
  return Object.fromEntries(
    Object.entries(error).flatMap(([field, messages]) =>
      Array.isArray(messages) && typeof messages[0] === "string"
        ? [[field, messages[0]]]
        : [],
    ),
  );
}

export type ManualEntryRequest = components["schemas"]["ManualEntryRequest"];
