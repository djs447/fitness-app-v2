import { UserAvatar } from "@/shared/components/user-avatar";
import { nameOf } from "@/shared/lib/names";

import type { UserSummary } from "../hooks/use-user-summary";
import { FollowButton } from "./follow-button";

/** One User in a list of people, with their Follow button. */
export function UserListItem({ user }: UserListItemProps) {
  const name = nameOf(user);

  return (
    <li
      aria-label={name}
      className="flex items-center gap-3 rounded-md border px-4 py-3"
    >
      <UserAvatar name={name} />
      <div className="flex min-w-0 flex-1 flex-col">
        <span className="truncate font-medium">{name}</span>
        <span className="truncate text-sm text-muted-foreground">
          @{user.username}
        </span>
      </div>
      <FollowButton user={user} />
    </li>
  );
}

interface UserListItemProps {
  user: UserSummary;
}
