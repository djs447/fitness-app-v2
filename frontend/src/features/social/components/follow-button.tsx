import { Button } from "@/components/ui/button";

import {
  type FollowAction,
  useFollowActions,
} from "../hooks/use-follow-actions";
import type { FollowState, UserSummary } from "../hooks/use-user-summary";

/**
 * The Follow button, showing the viewer's current state toward a User
 * (FR-SOC-010). Selecting it moves to the next state: Follow follows (or
 * sends a Follow Request); Requested withdraws it; Following unfollows;
 * Unblock lifts the viewer's Block.
 */
export function FollowButton({ user }: FollowButtonProps) {
  const change = useFollowActions(user.id);
  const { label, action, variant } = BUTTONS[user.follow_state];

  return (
    <Button
      size="sm"
      variant={variant}
      disabled={change.isPending}
      onClick={() => {
        change.mutate(action);
      }}
    >
      {label}
    </Button>
  );
}

const BUTTONS: Record<FollowState, ButtonState> = {
  not_following: { label: "Follow", action: "follow", variant: "default" },
  requested: { label: "Requested", action: "unfollow", variant: "outline" },
  following: { label: "Following", action: "unfollow", variant: "outline" },
  blocked: { label: "Unblock", action: "unblock", variant: "outline" },
};

interface ButtonState {
  label: string;
  action: FollowAction;
  variant: "default" | "outline";
}

interface FollowButtonProps {
  user: UserSummary;
}
