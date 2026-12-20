import {
  formatDuration,
  formatPace,
  formatSpeed,
  formatDistance,
  type UnitSystem,
} from "@/shared/lib/units";

import type { ActivityType } from "../hooks/use-activity-types";
import type { Workout } from "../hooks/use-workout";

/**
 * A Workout's quick Metrics: distance, pace or speed, and time (FR-FEED-005).
 * Pace or speed, and the units, come from the Activity Type definition and
 * the viewer's units (FR-MET-007).
 */
export function WorkoutStats({
  workout,
  activityType,
  units,
}: WorkoutStatsProps) {
  const stats = quickStats(workout, activityType, units);
  if (stats.length === 0) return null;
  return (
    <dl className="flex flex-wrap gap-x-8 gap-y-2">
      {stats.map(({ label, value }) => (
        <div key={label} className="flex flex-col">
          <dt className="text-xs text-muted-foreground">{label}</dt>
          <dd className="text-lg font-semibold tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function quickStats(
  { distance, duration }: Workout,
  activityType: ActivityType,
  units: UnitSystem,
) {
  const unit = activityType.distance_units[units];
  const stats: { label: string; value: string }[] = [];
  if (distance !== null)
    stats.push({ label: "Distance", value: formatDistance(distance, unit) });
  if (distance && duration) {
    const isPace = activityType.speed_display === "pace";
    stats.push({
      label: isPace ? "Pace" : "Speed",
      value: isPace
        ? formatPace(duration, distance, unit, activityType.pace_distance)
        : formatSpeed(duration, distance, unit),
    });
  }
  if (duration !== null)
    stats.push({ label: "Time", value: formatDuration(duration) });
  return stats;
}

interface WorkoutStatsProps {
  workout: Workout;
  activityType: ActivityType;
  units: UnitSystem;
}
