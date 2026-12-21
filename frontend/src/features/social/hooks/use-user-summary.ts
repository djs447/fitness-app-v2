import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";

import { socialQueryKeys } from "./query-keys";

export type UserSummary = components["schemas"]["UserSummary"];
export type FollowState = components["schemas"]["FollowStateEnum"];

/**
 * Another User and the viewer's Follow state toward them (FR-SOC-010). `null`
 * when the API answers 404, as it does for a User who blocked the viewer.
 */
export function useUserSummary(id: number) {
  return useQuery({
    queryKey: socialQueryKeys.user(id),
    queryFn: async () => fetchUserSummary(id),
  });
}

async function fetchUserSummary(id: number): Promise<UserSummary | null> {
  const { data, response } = await api.GET("/api/social/users/{id}/", {
    params: { path: { id } },
  });
  if (response.status === 404) return null;
  if (!data)
    throw new Error(
      `Could not load that User (HTTP ${String(response.status)}).`,
    );
  return data;
}
