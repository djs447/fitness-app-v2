import {
  ListChecks,
  Newspaper,
  Search,
  Settings,
  type LucideIcon,
} from "lucide-react";

/**
 * The signed-in navigation tabs (FR-FEED-001). Add each area here as it is
 * built: My Workouts, Calendar, Profile, Settings, search and the rest.
 */
export const NAV_ITEMS: readonly NavItem[] = [
  { to: "/", label: "Feed", icon: Newspaper },
  { to: "/workouts", label: "My Workouts", icon: ListChecks },
  { to: "/people", label: "Find People", icon: Search },
  { to: "/settings", label: "Settings", icon: Settings },
];

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
}
