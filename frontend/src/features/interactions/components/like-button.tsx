import { Heart } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/shared/lib/utils";

import { useToggleLike } from "../hooks/use-toggle-like";

/** Likes or unlikes a Workout; pressed while the viewer Likes it (FR-INT-001). */
export function LikeButton({ workoutId, isLiked }: LikeButtonProps) {
  const toggle = useToggleLike(workoutId);

  return (
    <Button
      variant="ghost"
      size="sm"
      aria-pressed={isLiked}
      disabled={toggle.isPending}
      onClick={() => {
        toggle.mutate(!isLiked);
      }}
    >
      <Heart
        aria-hidden="true"
        className={cn(isLiked && "fill-current text-destructive")}
      />
      Like
    </Button>
  );
}

interface LikeButtonProps {
  workoutId: number;
  isLiked: boolean;
}
