import { cn } from "@/shared/lib/utils";

/**
 * A User's avatar. Until avatar upload exists (FR-PROF-030) it shows the
 * initials of the name others see. Decorative: the name is always shown beside it.
 */
export function UserAvatar({ name, className }: UserAvatarProps) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        "flex size-10 shrink-0 items-center justify-center rounded-full bg-muted text-sm font-semibold text-muted-foreground uppercase",
        className,
      )}
    >
      {initials(name)}
    </span>
  );
}

function initials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word.charAt(0))
    .join("");
}

interface UserAvatarProps {
  name: string;
  className?: string;
}
