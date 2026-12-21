import { type SubmitEvent, useId, useState } from "react";
import { Link, useNavigate } from "react-router";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { PageShell } from "@/shared/components/page-shell";
import { browserTimeZone } from "@/shared/lib/time";

import {
  type Visibility,
  VisibilityField,
} from "../components/visibility-field";
import { useUploadWorkout } from "../hooks/use-upload-workout";
import { fitUploadSchema } from "../validation/fit-upload";

/**
 * FIT Upload of one file (FR-WKT-001). The file is checked here and again on
 * the server; once accepted, My Workouts shows it Processing.
 */
export function UploadWorkoutPage() {
  const { data: currentUser } = useCurrentUser();

  return (
    <PageShell title="Upload a .FIT file">
      {currentUser ? (
        <UploadForm defaultVisibility={currentUser.default_visibility} />
      ) : (
        <p role="status">Loading…</p>
      )}
    </PageShell>
  );
}

function UploadForm({ defaultVisibility }: { defaultVisibility: Visibility }) {
  const navigate = useNavigate();
  const upload = useUploadWorkout();
  const [visibility, setVisibility] = useState(defaultVisibility);
  const [error, setError] = useState<string | null>(null);
  const id = useId();

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = event.currentTarget.elements.namedItem("file");
    const file =
      input instanceof HTMLInputElement ? input.files?.[0] : undefined;
    const result = fitUploadSchema.safeParse(file);
    if (!result.success) {
      setError(result.error.issues[0]?.message ?? "Choose a .FIT file.");
      return;
    }
    setError(null);
    upload.mutate(
      { file: result.data, visibility, timeZone: browserTimeZone() },
      {
        onSuccess: () => {
          void navigate("/workouts", {
            state: { notice: "Your file is uploaded and being read." },
          });
        },
        onError: (failure) => {
          setError(failure.message);
        },
      },
    );
  }

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-6">
      <div className="flex flex-col gap-2">
        <Label htmlFor={`${id}-file`}>.FIT file</Label>
        <Input
          id={`${id}-file`}
          name="file"
          type="file"
          accept=".fit"
          aria-describedby={`${id}-hint${error ? ` ${id}-error` : ""}`}
          aria-invalid={error !== null}
        />
        <p id={`${id}-hint`} className="text-sm text-muted-foreground">
          One activity file from your watch or bike computer, up to 25 MB.
        </p>
        {error && (
          <p
            id={`${id}-error`}
            role="alert"
            className="text-sm text-destructive"
          >
            {error}
          </p>
        )}
      </div>
      <VisibilityField id={id} value={visibility} onChange={setVisibility} />
      <div className="flex gap-3">
        <Button type="submit" disabled={upload.isPending}>
          {upload.isPending ? "Uploading…" : "Upload"}
        </Button>
        <Button variant="outline" asChild>
          <Link to="/workouts">Cancel</Link>
        </Button>
      </div>
    </form>
  );
}
