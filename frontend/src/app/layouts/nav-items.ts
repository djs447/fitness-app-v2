import { ListChecks, Newspaper, Search, type LucideIcon } from "lucide-react";

/**
 * The signed-in navigation tabs (FR-FEED-001). Add each area here as it is
 * built: My Workouts, Calendar, Profile, search and the rest. Settings sits in
 * the account menu instead.
 */
export const NAV_ITEMS: readonly NavItem[] = [
  { to: "/", label: "Feed", icon: Newspaper },
  { to: "/workouts", label: "My Workouts", icon: ListChecks },
  { to: "/people", label: "Find People", icon: Search },
];

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
}
