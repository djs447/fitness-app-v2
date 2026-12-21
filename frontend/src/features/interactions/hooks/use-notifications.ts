import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { api } from "@/api/client";
import type { components } from "@/api/schema";
import { cursorOf } from "@/shared/lib/cursor";

import { interactionQueryKeys } from "./query-keys";

export type Notification = components["schemas"]["Notification"];

/**
 * How many Notifications the viewer has not seen, for the bell (FR-INT-008).
 *
 * Loaded once per page load: no polling, and no refetch when the tab regains
 * focus or the network returns. Marking Notifications read refreshes it.
 */
export function useUnreadNotificationCount() {
  return useQuery({
    queryKey: interactionQueryKeys.unreadNotificationCount,
    queryFn: async () => {
      const { data, response } = await api.GET(
        "/api/interactions/notifications/unread-count/",
      );
      if (!data)
        throw new Error(
          `Could not count Notifications (HTTP ${String(response.status)}).`,
        );
      return data.unread_count;
    },
    staleTime: Infinity,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
}

/**
 * The viewer's Notifications, newest first, 20 at a time. Mounted only while
 * the bell is open, so each opening loads them fresh; nothing refetches in
 * the background.
 */
export function useNotifications() {
  return useInfiniteQuery({
    queryKey: interactionQueryKeys.notificationList,
    queryFn: async ({ pageParam }) => {
      const { data, response } = await api.GET(
        "/api/interactions/notifications/",
        { params: { query: pageParam ? { cursor: pageParam } : {} } },
      );
      if (!data)
        throw new Error(
          `Could not load Notifications (HTTP ${String(response.status)}).`,
        );
      return data;
    },
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => cursorOf(lastPage.next),
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
}

/**
 * Marks read every Notification up to the newest one shown (FR-INT-008), so
 * one arriving meanwhile stays unread. Then the bell's count reloads.
 */
export function useMarkNotificationsRead() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (upTo: number) => {
      const { response } = await api.POST(
        "/api/interactions/notifications/mark-read/",
        { body: { up_to: upTo } },
      );
      if (!response.ok)
        throw new Error(
          `Could not mark Notifications read (HTTP ${String(response.status)}).`,
        );
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: interactionQueryKeys.unreadNotificationCount,
      });
    },
  });
}
