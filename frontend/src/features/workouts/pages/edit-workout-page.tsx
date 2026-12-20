import { useNavigate, useParams } from "react-router";

import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { PageShell } from "@/shared/components/page-shell";

import { ManualEntryForm } from "../components/manual-entry-form";
import { useActivityTypes } from "../hooks/use-activity-types";
import {
  hasUnexpectedError,
  useSaveWorkout,
  WorkoutSaveError,
} from "../hooks/use-save-workout";
import { useWorkout } from "../hooks/use-workout";

/**
 * Editing a Manual Entry (FR-WKT-023, FR-WKT-024). The Workout keeps its own
 * time zone, whatever the browser's is now.
 */
export function EditWorkoutPage() {
  const navigate = useNavigate();
  const workoutId = Number(useParams().workoutId);
  const { data: currentUser } = useCurrentUser();
  const activityTypes = useActivityTypes();
  const workout = useWorkout(workoutId);
  const save = useSaveWorkout(workoutId);

  if (activityTypes.isError) throw activityTypes.error;
  if (workout.isError) throw workout.error;
  if (!activityTypes.data || !currentUser || workout.isPending)
    return (
      <PageShell title="Edit Workout">
        <p role="status">Loading…</p>
      </PageShell>
    );
  if (!workout.data || workout.data.owner.id !== currentUser.id)
    return (
      <PageShell title="Workout not found">
        <p>This Workout does not exist, or you cannot edit it.</p>
      </PageShell>
    );

  return (
    <PageShell title="Edit Workout">
      <ManualEntryForm
        activityTypes={activityTypes.data}
        units={currentUser.units}
        timeZone={workout.data.time_zone}
        workout={workout.data}
        defaultVisibility={currentUser.default_visibility}
        serverErrors={
          save.error instanceof WorkoutSaveError ? save.error.fieldErrors : {}
        }
        hasUnexpectedError={hasUnexpectedError(save.error)}
        isSaving={save.isPending}
        cancelTo={`/workouts/${String(workoutId)}`}
        onSubmit={(request) => {
          save.mutate(request, {
            onSuccess: () => {
              void navigate(`/workouts/${String(workoutId)}`, {
                state: { notice: "Workout saved." },
              });
            },
          });
        }}
      />
    </PageShell>
  );
}
