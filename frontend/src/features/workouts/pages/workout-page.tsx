import { lazy, Suspense } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { Button } from "@/components/ui/button";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { LikeButton } from "@/features/interactions/components/like-button";
import { LikersDialog } from "@/features/interactions/components/likers-dialog";
import { WorkoutComments } from "@/features/interactions/components/workout-comments";
import { OwnerFollowControls } from "@/features/social/components/owner-follow-controls";
import { PageNotice } from "@/shared/components/page-notice";
import { PageShell } from "@/shared/components/page-shell";
import { UserAvatar } from "@/shared/components/user-avatar";
import { nameOf } from "@/shared/lib/names";
import { formatWorkoutStart } from "@/shared/lib/time";
import {
  formatMetric,
  type MetricDisplay,
  type UnitSystem,
} from "@/shared/lib/units";

import { ActivityTypeBadge } from "../components/activity-type-badge";
import { DeleteWorkoutButton } from "../components/delete-workout-button";
import { WorkoutStats } from "../components/workout-stats";
import {
  type ActivityType,
  useActivityTypes,
} from "../hooks/use-activity-types";
import { useDeleteWorkout } from "../hooks/use-delete-workout";
import { metricValueOf, type Workout, useWorkout } from "../hooks/use-workout";

/**
 * The Workout page: its summary (FR-MET-003). Its owner can edit any Workout,
 * download a FIT Upload's original file, and delete any Workout; anyone else can Follow or Block the owner.
 * Everyone who can see it can Like it and read and add Comments. A FIT Upload
 * adds its Route map, where shown, and charts of its Metrics (FR-MET-004, FR-MET-005).
 * Charts and the map come with FIT Uploads.
 */
export function WorkoutPage() {
  const navigate = useNavigate();
  const workoutId = Number(useParams().workoutId);
  const { data: currentUser } = useCurrentUser();
  const activityTypes = useActivityTypes();
  const workout = useWorkout(workoutId);
  const remove = useDeleteWorkout(workoutId);

  if (activityTypes.isError) throw activityTypes.error;
  if (workout.isError) throw workout.error;
  if (!activityTypes.data || !currentUser || workout.isPending)
    return (
      <PageShell title="Workout">
        <p role="status">Loading…</p>
      </PageShell>
    );
  const activityType = activityTypes.data.byKey.get(
    workout.data?.activity_type ?? "",
  );
  if (!workout.data || !activityType)
    return (
      <PageShell title="Workout not found">
        <p>This Workout does not exist, or you cannot see it.</p>
      </PageShell>
    );

  const isOwner = workout.data.owner.id === currentUser.id;
  const ownerName = nameOf(workout.data.owner);

  return (
    <PageShell title={workout.data.title}>
      <PageNotice />
      <div className="flex items-center gap-3">
        <UserAvatar name={ownerName} />
        <div className="flex flex-col">
          <span className="font-medium">{ownerName}</span>
          <span className="flex flex-wrap gap-x-2 text-sm text-muted-foreground">
            {workout.data.start_time && (
              <time dateTime={workout.data.start_time}>
                {formatWorkoutStart(
                  workout.data.start_time,
                  workout.data.time_zone,
                )}
              </time>
            )}
            {workout.data.location && <span>{workout.data.location}</span>}
            {workout.data.equipment && <span>{workout.data.equipment}</span>}
          </span>
        </div>
        {!isOwner && (
          <OwnerFollowControls
            ownerId={workout.data.owner.id}
            onBlocked={() => {
              // The Block hides this Workout, so leave for the Feed.
              void navigate("/", {
                state: { notice: `You blocked ${ownerName}.` },
              });
            }}
          />
        )}
      </div>
      <ActivityTypeBadge activityType={activityType} />
      <WorkoutStats
        workout={workout.data}
        activityType={activityType}
        units={currentUser.units}
      />
      <MetricList
        workout={workout.data}
        activityType={activityType}
        units={currentUser.units}
      />
      {workout.data.description && (
        <p className="whitespace-pre-line">{workout.data.description}</p>
      )}
      <Suspense fallback={<p role="status">Loading…</p>}>
        {workout.data.has_route && (
          <RouteMap
            workoutId={workout.data.id}
            color={activityType.color}
            isHidden={workout.data.hide_route}
          />
        )}
        {workout.data.source === "fit_upload" && (
          <MetricCharts
            workoutId={workout.data.id}
            display={displayFor(activityType, currentUser.units)}
          />
        )}
      </Suspense>
      {isOwner && (
        <div className="flex gap-3">
          <Button variant="outline" asChild>
            <Link to={`/workouts/${String(workoutId)}/edit`}>Edit</Link>
          </Button>
          {workout.data.source === "fit_upload" && (
            <Button variant="outline" asChild>
              {/* An authenticated download the API allows only to the owner (NFR-SEC-006). */}
              <a href={`/api/workouts/${String(workoutId)}/fit-file/`} download>
                Download .FIT file
              </a>
            </Button>
          )}
          <DeleteWorkoutButton
            isDeleting={remove.isPending}
            onConfirm={() => {
              remove.mutate(undefined, {
                onSuccess: () => {
                  void navigate("/workouts", {
                    state: { notice: "Workout deleted." },
                  });
                },
              });
            }}
          />
        </div>
      )}
      <div className="flex items-center gap-1 border-t pt-2">
        <LikeButton
          workoutId={workout.data.id}
          isLiked={workout.data.viewer_has_liked}
        />
        <LikersDialog
          workoutId={workout.data.id}
          likeCount={workout.data.like_count}
        />
      </div>
      <WorkoutComments workout={workout.data} />
    </PageShell>
  );
}

/** The Activity Type's other recorded Metrics, e.g. Elevation Gain and heart rate. */
function MetricList({ workout, activityType, units }: MetricListProps) {
  const display = displayFor(activityType, units);
  const rows = activityType.metrics.flatMap((metric) => {
    // Distance is already among the quick Metrics above.
    if (metric.kind === "length") return [];
    const value = metricValueOf(workout, metric.key);
    if (value === null) return [];
    return [
      {
        // A type that shows pace names its best speed as a pace.
        label:
          metric.kind === "speed" && activityType.speed_display === "pace"
            ? "Best pace"
            : metric.name,
        value: formatMetric(metric.kind, value, display),
      },
    ];
  });
  if (rows.length === 0) return null;
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1 text-sm">
      {rows.map(({ label, value }) => (
        <div key={label} className="contents">
          <dt className="text-muted-foreground">{label}</dt>
          <dd className="tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

/** How an Activity Type's Metrics are shown in the viewer's units. */
function displayFor(
  activityType: ActivityType,
  units: UnitSystem,
): MetricDisplay {
  return {
    lengthUnit: activityType.distance_units[units],
    units,
    cadenceUnit: activityType.cadence_unit,
    speedDisplay: activityType.speed_display,
    paceDistance: activityType.pace_distance,
  };
}

// MapLibre and Recharts are large and only this page uses them.
const RouteMap = lazy(async () => {
  const module = await import("../components/route-map");
  return { default: module.RouteMap };
});
const MetricCharts = lazy(async () => {
  const module = await import("../components/metric-charts");
  return { default: module.MetricCharts };
});

interface MetricListProps {
  workout: Workout;
  activityType: ActivityType;
  units: UnitSystem;
}
