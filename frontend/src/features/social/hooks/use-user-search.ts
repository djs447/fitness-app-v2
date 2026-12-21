import { useInfiniteQuery } from "@tanstack/react-query";

import { api } from "@/api/client";

import { socialQueryKeys } from "./query-keys";

/**
 * Users matching a search, 20 at a time by Username (FR-SOC-009). Waits
 * while `text` is null, so nothing is asked until the search is valid.
 */
export function useUserSearch(text: string | null) {
  return useInfiniteQuery({
    queryKey: socialQueryKeys.search(text ?? ""),
    queryFn: async ({ pageParam }) => fetchPage(text ?? "", pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => cursorOf(lastPage.next),
    enabled: text !== null,
  });
}

async function fetchPage(text: string, cursor: string | undefined) {
  const { data, response } = await api.GET("/api/social/users/", {
    params: { query: cursor ? { q: text, cursor } : { q: text } },
  });
  if (!data)
    throw new Error(
      `Could not search for people (HTTP ${String(response.status)}).`,
    );
  return data;
}

function cursorOf(next: string | null | undefined) {
  if (!next) return undefined;
  return new URL(next, location.origin).searchParams.get("cursor") ?? undefined;
}
