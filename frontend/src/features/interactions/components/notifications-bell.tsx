import { Bell } from "lucide-react";
import { useEffect, useRef } from "react";
import { Link } from "react-router";

import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { nameOf } from "@/shared/lib/names";
import { formatCommentTime } from "@/shared/lib/time";
import { cn } from "@/shared/lib/utils";

import {
  type Notification,
  useMarkNotificationsRead,
  useNotifications,
  useUnreadNotificationCount,
} from "../hooks/use-notifications";

/**
 * The header's Notifications bell, with the count of unread Notifications
 * (FR-INT-008). Opening it lists them and marks them read. Always shown, so
 * earlier Notifications stay reachable.
 */
export function NotificationsBell() {
  const { data: unread = 0 } = useUnreadNotificationCount();

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={
            unread > 0
              ? `Notifications: ${String(unread)} unread`
              : "Notifications"
          }
          className="relative text-brand-foreground hover:bg-brand-hover hover:text-brand-foreground focus-visible:ring-brand-accent"
        >
          <Bell aria-hidden="true" />
          {unread > 0 && (
            <span
              aria-hidden="true"
              className="absolute -top-0.5 -right-0.5 flex min-w-4 items-center justify-center rounded-full bg-brand-accent px-1 text-[0.625rem] leading-4 font-semibold text-brand"
            >
              {unread}
            </span>
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-80">
        <DropdownMenuLabel>Notifications</DropdownMenuLabel>
        <DropdownMenuSeparator />
        <NotificationList />
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/** The list inside the open bell. Mounting it loads the list and marks it read. */
function NotificationList() {
  const notifications = useNotifications();
  const markRead = useMarkNotificationsRead();
  const markedFor = useRef<number | null>(null);
  const items = notifications.data?.pages.flatMap((page) => page.results) ?? [];
  const newest = items[0];
  const hasUnread = items.some((item) => !item.is_read);

  useEffect(() => {
    // Mark once per opening, up to the newest Notification this opening showed.
    if (!newest || !hasUnread || markedFor.current === newest.id) return;
    markedFor.current = newest.id;
    markRead.mutate(newest.id);
  }, [newest, hasUnread, markRead]);

  if (notifications.isError)
    return <p className="px-2 py-1.5 text-sm">Could not load Notifications.</p>;
  if (notifications.isPending)
    return (
      <p role="status" className="px-2 py-1.5 text-sm">
        Loading…
      </p>
    );
  if (items.length === 0)
    return (
      <p className="px-2 py-1.5 text-sm text-muted-foreground">
        No Notifications yet.
      </p>
    );

  return (
    <div className="max-h-[60svh] overflow-y-auto">
      {items.map((item) => (
        <NotificationItem key={item.id} notification={item} />
      ))}
      {notifications.hasNextPage && (
        <DropdownMenuItem
          disabled={notifications.isFetchingNextPage}
          onSelect={(event) => {
            // Keep the list open while the next page loads.
            event.preventDefault();
            void notifications.fetchNextPage();
          }}
        >
          Show more
        </DropdownMenuItem>
      )}
    </div>
  );
}

function NotificationItem({ notification }: { notification: Notification }) {
  return (
    <DropdownMenuItem asChild>
      <Link
        to={linkFor(notification)}
        className="flex flex-col items-start gap-0.5"
      >
        <span
          className={cn("text-sm", !notification.is_read && "font-semibold")}
        >
          {!notification.is_read && <span className="sr-only">Unread: </span>}
          {messageFor(notification)}
        </span>
        <time
          dateTime={notification.created_at}
          className="text-xs text-muted-foreground"
        >
          {formatCommentTime(notification.created_at)}
        </time>
      </Link>
    </DropdownMenuItem>
  );
}

/** What a Notification says, e.g. "Kim Lee Liked Morning Run" (FR-INT-007). */
function messageFor(notification: Notification) {
  const actor = nameOf(notification.actor);
  const title = notification.workout?.title ?? "your Workout";
  switch (notification.kind) {
    case "follow":
      return `${actor} followed you`;
    case "follow_request":
      return `${actor} asked to follow you`;
    case "like":
      return `${actor} Liked ${title}`;
    case "comment":
      return `${actor} Commented on ${title}`;
  }
}

/** Where a Notification leads: the Workout it concerns, or the User (FR-INT-008). */
function linkFor(notification: Notification) {
  if (notification.workout)
    return `/workouts/${String(notification.workout.id)}`;
  // TODO(Profile slice): link to the User's profile page once it exists,
  // instead of a Find People search for their Username.
  return `/people?q=${encodeURIComponent(notification.actor.username)}`;
}
