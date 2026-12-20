import {
  Activity,
  Bike,
  Footprints,
  Waves,
  type LucideIcon,
} from "lucide-react";

import type { ActivityType } from "../hooks/use-activity-types";

/**
 * An Activity Type's icon and name. Its color comes from the definition and is
 * never the only signal: the name is always written out (NFR-ACC-001).
 */
export function ActivityTypeBadge({ activityType }: ActivityTypeBadgeProps) {
  return (
    <span className="inline-flex items-center gap-1.5 text-sm font-medium">
      <ActivityTypeIcon
        activityType={activityType}
        className="size-4"
        style={{ color: activityType.color }}
      />
      {activityType.name}
    </span>
  );
}

/** The icon named by an Activity Type's definition; decorative. */
export function ActivityTypeIcon({
  activityType,
  className,
  style,
}: ActivityTypeIconProps) {
  const Icon = ICONS[activityType.icon] ?? Activity;
  return <Icon aria-hidden="true" className={className} style={style} />;
}

/** The icon set Activity Type definitions name their icons from. */
const ICONS: Partial<Record<string, LucideIcon>> = {
  activity: Activity,
  bike: Bike,
  footprints: Footprints,
  waves: Waves,
};

interface ActivityTypeBadgeProps {
  activityType: ActivityType;
}

interface ActivityTypeIconProps {
  activityType: ActivityType;
  className?: string;
  style?: React.CSSProperties;
}
