import { Button } from "@/components/ui/button";
import { useBlockedUsers } from "@/features/social/hooks/use-blocked-users";
import { useFollowActions } from "@/features/social/hooks/use-follow-actions";
import type { UserSummary } from "@/features/social/hooks/use-user-summary";
import { UserAvatar } from "@/shared/components/user-avatar";
import { nameOf } from "@/shared/lib/names";

/** The Users the viewer has blocked, each with Unblock (FR-SOC-013). */
export function BlockedUsersList() {
  const blocked = useBlockedUsers();

  if (blocked.isError) throw blocked.error;
  if (blocked.isPending) return <p role="status">Loading…</p>;
  if (blocked.data.length === 0) return <p>You have not blocked anyone.</p>;

  return (
    <ul className="flex flex-col gap-2">
      {blocked.data.map((user) => (
        <BlockedUserRow key={user.id} user={user} />
      ))}
    </ul>
  );
}

function BlockedUserRow({ user }: { user: UserSummary }) {
  const change = useFollowActions(user.id);
  const name = nameOf(user);

  return (
    <li className="flex items-center gap-3 rounded-md border px-4 py-3">
      <UserAvatar name={name} />
      <span className="min-w-0 flex-1 truncate font-medium">{name}</span>
      <Button
        size="sm"
        variant="outline"
        aria-label={`Unblock ${name}`}
        disabled={change.isPending}
        onClick={() => {
          change.mutate("unblock");
        }}
      >
        Unblock
      </Button>
    </li>
  );
}
