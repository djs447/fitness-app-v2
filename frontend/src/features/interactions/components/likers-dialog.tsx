import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { FollowButton } from "@/features/social/components/follow-button";
import type { UserSummary } from "@/features/social/hooks/use-user-summary";
import { UserAvatar } from "@/shared/components/user-avatar";
import { nameOf } from "@/shared/lib/names";
import { useState } from "react";

import { useLikers } from "../hooks/use-likers";
import { countOf } from "./counts";

/**
 * The Like count, which opens the list of who Liked the Workout, each with
 * a Follow button (FR-INT-002, FR-FEED-005). With no Likes it is plain text.
 */
export function LikersDialog({ workoutId, likeCount }: LikersDialogProps) {
  const [isOpen, setIsOpen] = useState(false);
  const label = countOf(likeCount, "Like");
  if (likeCount === 0)
    return <span className="text-sm text-muted-foreground">{label}</span>;

  return (
    <Dialog open={isOpen} onOpenChange={setIsOpen}>
      <DialogTrigger asChild>
        <Button variant="link" size="sm" className="px-1 text-muted-foreground">
          {label}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Liked by</DialogTitle>
          <DialogDescription className="sr-only">
            The people who Liked this Workout, newest first.
          </DialogDescription>
        </DialogHeader>
        <LikerList workoutId={workoutId} isOpen={isOpen} />
      </DialogContent>
    </Dialog>
  );
}

function LikerList({
  workoutId,
  isOpen,
}: {
  workoutId: number;
  isOpen: boolean;
}) {
  const likers = useLikers(workoutId, isOpen);

  if (likers.isError) return <p role="alert">Could not load who Liked it.</p>;
  if (likers.isPending) return <p role="status">Loading…</p>;
  const users = likers.data.pages.flatMap((page) => page.results);

  return (
    <div className="flex max-h-[60svh] flex-col gap-2 overflow-y-auto">
      <ul className="flex flex-col gap-2">
        {users.map((user) => (
          <LikerItem key={user.id} user={user} />
        ))}
      </ul>
      {likers.hasNextPage && (
        <Button
          variant="outline"
          disabled={likers.isFetchingNextPage}
          onClick={() => {
            void likers.fetchNextPage();
          }}
        >
          Show more
        </Button>
      )}
    </div>
  );
}

function LikerItem({ user }: { user: UserSummary }) {
  const { data: currentUser } = useCurrentUser();
  const name = nameOf(user);

  return (
    <li aria-label={name} className="flex items-center gap-3">
      <UserAvatar name={name} className="size-8" />
      <span className="min-w-0 flex-1 truncate font-medium">{name}</span>
      {user.id !== currentUser?.id && <FollowButton user={user} />}
    </li>
  );
}

interface LikersDialogProps {
  workoutId: number;
  likeCount: number;
}
