import { type SubmitEvent, useId, useState } from "react";
import { Link } from "react-router";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

import type { FitUploadChanges } from "../hooks/use-edit-fit-upload";
import type { Workout } from "../hooks/use-workout";
import { VisibilityField } from "./visibility-field";

/**
 * Editing a FIT Upload: its title, description, Visibility and allow-comments.
 * Its recorded data came from the file and cannot be edited (FR-WKT-024).
 */
export function FitUploadEditForm({
  workout,
  isSaving,
  hasError,
  cancelTo,
  onSubmit,
}: FitUploadEditFormProps) {
  const id = useId();
  const [visibility, setVisibility] = useState(workout.visibility);
  const [allowComments, setAllowComments] = useState(workout.allow_comments);
  const [hideRoute, setHideRoute] = useState(workout.hide_route);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    onSubmit({
      title: textOf(form, "title").trim(),
      description: textOf(form, "description"),
      visibility,
      allow_comments: allowComments,
      hide_route: hideRoute,
    });
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-6">
      <p className="text-sm text-muted-foreground">
        Times, distance and Metrics come from the .FIT file and cannot be
        edited.
      </p>
      <div className="flex flex-col gap-2">
        <Label htmlFor={`${id}-title`}>Title</Label>
        <Input
          id={`${id}-title`}
          name="title"
          maxLength={100}
          defaultValue={workout.title}
        />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor={`${id}-description`}>Description</Label>
        <Textarea
          id={`${id}-description`}
          name="description"
          maxLength={2000}
          defaultValue={workout.description}
        />
      </div>
      <VisibilityField id={id} value={visibility} onChange={setVisibility} />
      <div className="flex items-center gap-3">
        <Checkbox
          id={`${id}-comments`}
          checked={allowComments}
          onCheckedChange={(checked) => {
            setAllowComments(checked === true);
          }}
        />
        <Label htmlFor={`${id}-comments`}>Allow comments</Label>
      </div>
      <div className="flex items-start gap-3">
        <Checkbox
          id={`${id}-hide-route`}
          checked={hideRoute}
          aria-describedby={`${id}-hide-route-hint`}
          onCheckedChange={(checked) => {
            setHideRoute(checked === true);
          }}
        />
        <div className="flex flex-col gap-1">
          <Label htmlFor={`${id}-hide-route`}>Hide Route</Label>
          <span
            id={`${id}-hide-route-hint`}
            className="text-sm text-muted-foreground"
          >
            Only you will see its map and thumbnail.
          </span>
        </div>
      </div>
      {hasError && (
        <p role="alert" className="text-sm text-destructive">
          The Workout could not be saved. Try again.
        </p>
      )}
      <div className="flex gap-3">
        <Button type="submit" disabled={isSaving}>
          Save Workout
        </Button>
        <Button variant="outline" asChild>
          <Link to={cancelTo}>Cancel</Link>
        </Button>
      </div>
    </form>
  );
}

function textOf(form: FormData, name: string) {
  const value = form.get(name);
  return typeof value === "string" ? value : "";
}

interface FitUploadEditFormProps {
  workout: Workout;
  isSaving: boolean;
  hasError: boolean;
  cancelTo: string;
  onSubmit: (changes: FitUploadChanges) => void;
}
