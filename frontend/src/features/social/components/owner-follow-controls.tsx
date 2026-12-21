import { useUserSummary } from "../hooks/use-user-summary";
import { FollowButton } from "./follow-button";
import { UserActionsMenu } from "./user-actions-menu";

/**
 * The Follow button and actions menu for a Workout's owner, shown to anyone
 * else who views it. Shows nothing until the owner's Follow state is known.
 */
export function OwnerFollowControls({
  ownerId,
  onBlocked,
}: OwnerFollowControlsProps) {
  const { data: owner } = useUserSummary(ownerId);
  if (!owner) return null;

  return (
    <div className="ml-auto flex items-center gap-1">
      <FollowButton user={owner} />
      {owner.follow_state !== "blocked" && (
        <UserActionsMenu user={owner} onBlocked={onBlocked} />
      )}
    </div>
  );
}

interface OwnerFollowControlsProps {
  ownerId: number;
  onBlocked: () => void;
}
