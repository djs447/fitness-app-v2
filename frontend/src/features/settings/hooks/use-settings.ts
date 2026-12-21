import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";
import { socialQueryKeys } from "@/features/social/hooks/query-keys";

const SETTINGS_KEY = ["accounts", "settings"] as const;

/** The signed-in User's own Settings. */
export function useSettings() {
  return useQuery({ queryKey: SETTINGS_KEY, queryFn: fetchSettings });
}

/**
 * Changes Settings. Turning Approve Followers off accepts every waiting
 * Follow Request on the server, so the Followers menu reloads too.
 */
export function useUpdateSettings() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (changes: PatchedSettings) => {
      const { data, response } = await api.PATCH("/api/accounts/settings/", {
        body: changes,
      });
      if (!data)
        throw new Error(
          `Could not save Settings (HTTP ${String(response.status)}).`,
        );
      return data;
    },
    onSuccess: async (settings) => {
      queryClient.setQueryData(SETTINGS_KEY, settings);
      await queryClient.invalidateQueries({
        queryKey: socialQueryKeys.followRequests,
      });
    },
  });
}

async function fetchSettings() {
  const { data, response } = await api.GET("/api/accounts/settings/");
  if (!data)
    throw new Error(
      `Could not load Settings (HTTP ${String(response.status)}).`,
    );
  return data;
}

type PatchedSettings = components["schemas"]["PatchedSettingsRequest"];
