import { Ellipsis } from "lucide-react";
import { useState } from "react";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { nameOf } from "@/shared/lib/names";

import { useFollowActions } from "../hooks/use-follow-actions";
import type { UserSummary } from "../hooks/use-user-summary";

/**
 * A menu of further actions toward another User. For now it holds Block,
 * which asks for confirmation first (FR-SOC-011).
 */
export function UserActionsMenu({ user, onBlocked }: UserActionsMenuProps) {
  const [isConfirming, setIsConfirming] = useState(false);
  const change = useFollowActions(user.id, (_summary, action) => {
    if (action === "block") onBlocked();
  });
  const name = nameOf(user);

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            variant="ghost"
            size="icon"
            aria-label={`More actions for ${name}`}
          >
            <Ellipsis aria-hidden="true" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem
            variant="destructive"
            onSelect={() => {
              setIsConfirming(true);
            }}
          >
            Block
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <AlertDialog open={isConfirming} onOpenChange={setIsConfirming}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Block {name}?</AlertDialogTitle>
            <AlertDialogDescription>
              This removes any Follow between you, and they won&apos;t be able
              to see your Workouts or find you.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              variant="destructive"
              disabled={change.isPending}
              onClick={() => {
                change.mutate("block");
              }}
            >
              Block {name}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}

interface UserActionsMenuProps {
  user: UserSummary;
  onBlocked: () => void;
}
