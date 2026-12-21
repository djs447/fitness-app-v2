import {
  type InfiniteData,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";
import { workoutQueryKeys } from "@/features/workouts/hooks/query-keys";

import { socialQueryKeys } from "./query-keys";
import type { UserSummary } from "./use-user-summary";

/** What the viewer can do to another User from a Follow button or its menu. */
export type FollowAction = "follow" | "unfollow" | "block" | "unblock";

/**
 * Follows, unfollows, blocks or unblocks one User (FR-SOC-001, FR-SOC-004,
 * FR-SOC-011, FR-SOC-013). The answer carries the new Follow state, which
 * replaces the User wherever the cache holds them.
 *
 * `onChanged` runs after each success. It belongs to the mutation rather than
 * to one `mutate` call, so it still runs if the change unmounts the control
 * that made it, as a Block does to the menu holding it.
 */
export function useFollowActions(
  userId: number,
  onChanged?: (summary: UserSummary, action: FollowAction) => void,
) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (action: FollowAction) => send(userId, action),
    onSuccess: async (summary, action) => {
      queryClient.setQueryData(socialQueryKeys.user(userId), summary);
      queryClient.setQueriesData<InfiniteData<SearchPage>>(
        { queryKey: socialQueryKeys.searches },
        (pages) => pages && replaceUser(pages, summary),
      );
      onChanged?.(summary, action);
      // Who the viewer follows and blocks decides what the Feed shows.
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: socialQueryKeys.blocks }),
        queryClient.invalidateQueries({ queryKey: workoutQueryKeys.all }),
      ]);
    },
  });
}

async function send(id: number, action: FollowAction) {
  const { data, response } = await REQUESTS[action](id);
  if (!data)
    throw new Error(
      `Could not ${action} that User (HTTP ${String(response.status)}).`,
    );
  return data;
}

const REQUESTS = {
  follow: async (id: number) =>
    api.POST("/api/social/users/{id}/follow/", pathOf(id)),
  unfollow: async (id: number) =>
    api.DELETE("/api/social/users/{id}/follow/", pathOf(id)),
  block: async (id: number) =>
    api.POST("/api/social/users/{id}/block/", pathOf(id)),
  unblock: async (id: number) =>
    api.DELETE("/api/social/users/{id}/block/", pathOf(id)),
} as const;

function pathOf(id: number) {
  return { params: { path: { id } } };
}

function replaceUser(
  pages: InfiniteData<SearchPage>,
  summary: UserSummary,
): InfiniteData<SearchPage> {
  return {
    ...pages,
    pages: pages.pages.map((page) => ({
      ...page,
      results: page.results.map((user) =>
        user.id === summary.id ? summary : user,
      ),
    })),
  };
}

type SearchPage = components["schemas"]["PaginatedUserSummaryList"];
