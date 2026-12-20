import { useNavigate } from "react-router";

import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { PageShell } from "@/shared/components/page-shell";
import { browserTimeZone } from "@/shared/lib/time";

import { ManualEntryForm } from "../components/manual-entry-form";
import { useActivityTypes } from "../hooks/use-activity-types";
import {
  hasUnexpectedError,
  useSaveWorkout,
  WorkoutSaveError,
} from "../hooks/use-save-workout";

/** Manual Entry of a new Workout (FR-WKT-010), in the browser's time zone. */
export function NewWorkoutPage() {
  const navigate = useNavigate();
  const { data: currentUser } = useCurrentUser();
  const activityTypes = useActivityTypes();
  const save = useSaveWorkout();

  if (activityTypes.isError) throw activityTypes.error;

  return (
    <PageShell title="Add Workout">
      {!activityTypes.data || !currentUser ? (
        <p role="status">Loading…</p>
      ) : (
        <ManualEntryForm
          activityTypes={activityTypes.data}
          units={currentUser.units}
          timeZone={browserTimeZone()}
          defaultVisibility={currentUser.default_visibility}
          serverErrors={
            save.error instanceof WorkoutSaveError ? save.error.fieldErrors : {}
          }
          hasUnexpectedError={hasUnexpectedError(save.error)}
          isSaving={save.isPending}
          cancelTo="/workouts"
          onSubmit={(request) => {
            save.mutate(request, {
              onSuccess: () => {
                void navigate("/workouts", {
                  state: { notice: "Workout saved." },
                });
              },
            });
          }}
        />
      )}
    </PageShell>
  );
}
