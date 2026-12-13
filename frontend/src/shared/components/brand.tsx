import { Activity } from "lucide-react";

import { cn } from "@/shared/lib/utils";

import { APP_NAME } from "../config/brand";

/**
 * The logo and app name. The icon tile holds the logo's place: swap it for the
 * real logo here once there is one, and every header and footer follows.
 */
export function Brand({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 font-bold tracking-wide",
        className,
      )}
    >
      <span
        aria-hidden="true"
        className="grid size-8 place-items-center rounded-md bg-brand-accent text-brand"
      >
        <Activity className="size-5" />
      </span>
      <span>{APP_NAME}</span>
    </span>
  );
}
