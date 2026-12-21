import { useNavigate, useParams } from "react-router";

import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { PageShell } from "@/shared/components/page-shell";

import { FitUploadEditForm } from "../components/fit-upload-edit-form";
import { ManualEntryForm } from "../components/manual-entry-form";
import { useEditFitUpload } from "../hooks/use-edit-fit-upload";
import { useActivityTypes } from "../hooks/use-activity-types";
import {
  hasUnexpectedError,
  useSaveWorkout,
  WorkoutSaveError,
} from "../hooks/use-save-workout";
import { useWorkout } from "../hooks/use-workout";

/**
 * Editing a Workout (FR-WKT-023, FR-WKT-024). A Manual Entry edits every field
 * and keeps its own time zone, whatever the browser's is now; a FIT Upload
 * edits only what is not recorded data.
 */
export function EditWorkoutPage() {
  const navigate = useNavigate();
  const workoutId = Number(useParams().workoutId);
  const { data: currentUser } = useCurrentUser();
  const activityTypes = useActivityTypes();
  const workout = useWorkout(workoutId);
  const save = useSaveWorkout(workoutId);
  const editUpload = useEditFitUpload(workoutId);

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

  function returnToWorkout() {
    void navigate(`/workouts/${String(workoutId)}`, {
      state: { notice: "Workout saved." },
    });
  }

  if (workout.data.source === "fit_upload")
    return (
      <PageShell title="Edit Workout">
        <FitUploadEditForm
          workout={workout.data}
          isSaving={editUpload.isPending}
          hasError={editUpload.isError}
          cancelTo={`/workouts/${String(workoutId)}`}
          onSubmit={(changes) => {
            editUpload.mutate(changes, { onSuccess: returnToWorkout });
          }}
        />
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
          save.mutate(request, { onSuccess: returnToWorkout });
        }}
      />
    </PageShell>
  );
}
