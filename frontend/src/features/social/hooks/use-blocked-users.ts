import { useQuery } from "@tanstack/react-query";

import { api } from "@/api/client";

import { socialQueryKeys } from "./query-keys";

/** The Users the viewer has blocked, by Username (FR-SOC-013). */
export function useBlockedUsers() {
  return useQuery({
    queryKey: socialQueryKeys.blocks,
    queryFn: fetchBlockedUsers,
  });
}

async function fetchBlockedUsers() {
  const { data, response } = await api.GET("/api/social/blocks/");
  if (!data)
    throw new Error(
      `Could not load blocked Users (HTTP ${String(response.status)}).`,
    );
  return data;
}
