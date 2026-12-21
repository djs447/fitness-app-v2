import { useId } from "react";
import { Link } from "react-router";

import { WorkoutCardInteractions } from "@/features/interactions/components/workout-card-interactions";
import { UserAvatar } from "@/shared/components/user-avatar";
import { nameOf } from "@/shared/lib/names";
import { formatWorkoutStart } from "@/shared/lib/time";
import type { UnitSystem } from "@/shared/lib/units";

import type { ActivityTypes } from "../hooks/use-activity-types";
import type { Workout } from "../hooks/use-workout";
import { ActivityTypeBadge } from "./activity-type-badge";
import { WorkoutStats } from "./workout-stats";

/**
 * One Workout in the Feed or My Workouts (FR-FEED-005): who, when and where,
 * the title and Activity Type, the quick Metrics, and a last row of Like and
 * Comment. A Processing or Failed upload shows as a placeholder its owner
 * alone sees, and takes no Likes or Comments (FR-WKT-008).
 */
export function WorkoutCard({
  workout,
  activityTypes,
  units,
}: WorkoutCardProps) {
  const titleId = useId();
  const activityType = activityTypes.byKey.get(workout.activity_type ?? "");
  const ownerName = nameOf(workout.owner);

  if (workout.processing_status !== "ready" || !activityType)
    return <PlaceholderCard workout={workout} />;

  return (
    <article
      aria-labelledby={titleId}
      className="flex flex-col gap-3 rounded-xl border bg-card p-4 text-card-foreground shadow-sm"
    >
      <header className="flex items-center gap-3">
        <UserAvatar name={ownerName} />
        <div className="flex min-w-0 flex-col">
          <span className="truncate font-medium">{ownerName}</span>
          <span className="flex flex-wrap gap-x-2 text-sm text-muted-foreground">
            {workout.start_time && (
              <time dateTime={workout.start_time}>
                {formatWorkoutStart(workout.start_time, workout.time_zone)}
              </time>
            )}
            {workout.location && <span>{workout.location}</span>}
            {workout.equipment && <span>{workout.equipment}</span>}
          </span>
        </div>
      </header>
      <div className="flex flex-col gap-1">
        <ActivityTypeBadge activityType={activityType} />
        <h2 id={titleId} className="text-lg font-semibold break-words">
          <Link
            to={`/workouts/${String(workout.id)}`}
            className="rounded-sm hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            {workout.title}
          </Link>
        </h2>
      </div>
      <WorkoutStats
        workout={workout}
        activityType={activityType}
        units={units}
      />
      {workout.description && (
        <p className="line-clamp-3 text-sm whitespace-pre-line text-muted-foreground">
          {workout.description}
        </p>
      )}
      <WorkoutCardInteractions workout={workout} />
    </article>
  );
}

function PlaceholderCard({ workout }: { workout: Workout }) {
  const titleId = useId();
  const isFailed = workout.processing_status === "failed";
  return (
    <article
      aria-labelledby={titleId}
      className="flex flex-col gap-1 rounded-xl border border-dashed p-4"
    >
      <h2 id={titleId} className="font-semibold">
        {isFailed ? "Upload failed" : "Processing your .FIT file"}
      </h2>
      <p className="text-sm text-muted-foreground">
        {isFailed
          ? "This file could not become a Workout."
          : "Your Workout will appear here once the file has been read."}
      </p>
    </article>
  );
}

interface WorkoutCardProps {
  workout: Workout;
  activityTypes: ActivityTypes;
  units: UnitSystem;
}
