import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";

import { workoutQueryKeys } from "./query-keys";
import type { Visibility } from "../components/visibility-field";

/**
 * Uploads one .FIT file (FR-WKT-001). The answer is its Processing Workout;
 * a refusal comes back as the server's reason (FR-WKT-006).
 */
export function useUploadWorkout() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ file, visibility, timeZone }: Upload) => {
      const form = new FormData();
      form.append("file", file, file.name);
      form.append("visibility", visibility);
      form.append("time_zone", timeZone);
      const { data, error, response } = await api.POST(
        "/api/workouts/uploads/",
        {
          // The generated type describes the multipart fields; FormData carries them.
          body: { file: "", time_zone: timeZone, visibility },
          bodySerializer: () => form,
        },
      );
      if (data) return data;
      throw new Error(
        reasonOf(error) ??
          `Could not upload the file (HTTP ${String(response.status)}).`,
      );
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: workoutQueryKeys.lists });
    },
  });
}

function reasonOf(error: unknown): string | undefined {
  if (typeof error !== "object" || error === null || !("file" in error))
    return undefined;
  const messages: unknown = error.file;
  if (!Array.isArray(messages)) return undefined;
  const [first] = messages as unknown[];
  return typeof first === "string" ? first : undefined;
}

interface Upload {
  file: File;
  visibility: Visibility;
  timeZone: string;
}
