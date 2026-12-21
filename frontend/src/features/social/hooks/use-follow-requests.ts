import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";

import { socialQueryKeys } from "./query-keys";

export type FollowRequest = components["schemas"]["FollowRequest"];

/**
 * The Follow Requests waiting for the viewer's answer (FR-SOC-003).
 *
 * Loaded once per page load: no polling, and no refetch when the tab
 * regains focus or the network returns. Answering a request refreshes it.
 */
export function useFollowRequests() {
  return useQuery({
    queryKey: socialQueryKeys.followRequests,
    queryFn: fetchFollowRequests,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
}

/** Accepts or declines one Follow Request, then reloads the list. */
export function useAnswerFollowRequest() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, answer }: Answer) => {
      const params = { params: { path: { id } } };
      const { response } =
        answer === "accept"
          ? await api.POST("/api/social/follow-requests/{id}/accept/", params)
          : await api.POST("/api/social/follow-requests/{id}/decline/", params);
      if (!response.ok)
        throw new Error(
          `Could not ${answer} the Follow Request (HTTP ${String(response.status)}).`,
        );
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: socialQueryKeys.followRequests,
      });
    },
  });
}

async function fetchFollowRequests() {
  const { data, response } = await api.GET("/api/social/follow-requests/");
  if (!data)
    throw new Error(
      `Could not load Follow Requests (HTTP ${String(response.status)}).`,
    );
  return data;
}

interface Answer {
  id: number;
  answer: "accept" | "decline";
}
