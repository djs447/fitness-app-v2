import { UserPlus } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { nameOf } from "@/shared/lib/names";

import {
  type FollowRequest,
  useAnswerFollowRequest,
  useFollowRequests,
} from "../hooks/use-follow-requests";

/**
 * The header's Followers menu: pending Follow Requests, each with Accept
 * and Decline (FR-SOC-003). Hidden while none are waiting.
 */
export function FollowersMenu() {
  const { data } = useFollowRequests();
  if (!data || data.count === 0) return null;

  const more = data.count - data.results.length;

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Followers: ${pendingLabel(data.count)}`}
          className="relative text-brand-foreground hover:bg-brand-hover hover:text-brand-foreground focus-visible:ring-brand-accent"
        >
          <UserPlus aria-hidden="true" />
          <span
            aria-hidden="true"
            className="absolute -top-0.5 -right-0.5 flex min-w-4 items-center justify-center rounded-full bg-brand-accent px-1 text-[0.625rem] leading-4 font-semibold text-brand"
          >
            {data.count}
          </span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-72">
        <DropdownMenuLabel>Follow Requests</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {data.results.map((request) => (
          <RequestRow key={request.id} request={request} />
        ))}
        {more > 0 && (
          <p className="px-2 py-1.5 text-sm text-muted-foreground">
            and {more} more
          </p>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function RequestRow({ request }: { request: FollowRequest }) {
  const answer = useAnswerFollowRequest();
  const name = nameOf(request.follower);

  function answerWith(choice: "accept" | "decline") {
    return (event: Event) => {
      // Keep the menu open so the next request can be answered.
      event.preventDefault();
      answer.mutate({ id: request.id, answer: choice });
    };
  }

  return (
    <DropdownMenuGroup className="flex items-center gap-1 px-2 py-1">
      <span className="min-w-0 flex-1 truncate text-sm">{name}</span>
      <DropdownMenuItem
        aria-label={`Accept ${name}`}
        disabled={answer.isPending}
        onSelect={answerWith("accept")}
        className="font-medium"
      >
        Accept
      </DropdownMenuItem>
      <DropdownMenuItem
        aria-label={`Decline ${name}`}
        disabled={answer.isPending}
        onSelect={answerWith("decline")}
      >
        Decline
      </DropdownMenuItem>
    </DropdownMenuGroup>
  );
}

function pendingLabel(count: number) {
  return `${String(count)} pending Follow Request${count === 1 ? "" : "s"}`;
}
