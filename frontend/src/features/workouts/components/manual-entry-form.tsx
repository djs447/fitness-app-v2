import { useId, type ReactNode, type SubmitEvent } from "react";
import { Link } from "react-router";

import type { components } from "@/api/schema";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Textarea } from "@/components/ui/textarea";
import { nowInZone } from "@/shared/lib/time";
import type { LengthUnit, UnitSystem } from "@/shared/lib/units";
import { cn } from "@/shared/lib/utils";

import type { ActivityTypes } from "../hooks/use-activity-types";
import { useManualEntryForm } from "../hooks/use-manual-entry-form";
import type { ManualEntryRequest } from "../hooks/use-save-workout";
import type { Workout } from "../hooks/use-workout";
import type { FieldErrors } from "../validation/manual-entry";
import { ActivityTypeIcon } from "./activity-type-badge";

/**
 * The Manual Entry form, for a new Workout or an edit (FR-WKT-010,
 * FR-WKT-023). The Metric fields follow the chosen Activity Type's definition.
 */
export function ManualEntryForm({
  activityTypes,
  units,
  timeZone,
  workout,
  defaultVisibility,
  serverErrors,
  hasUnexpectedError,
  isSaving,
  cancelTo,
  onSubmit,
}: ManualEntryFormProps) {
  const form = useManualEntryForm({
    activityTypes,
    units,
    timeZone,
    workout,
    defaultVisibility,
  });
  const id = useId();
  const { values } = form.form;
  // Fresh client checks win; otherwise show what the server said last.
  const errors: FieldErrors =
    Object.keys(form.errors).length > 0 ? form.errors : serverErrors;

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const request = form.toRequest();
    if (request) onSubmit(request);
  }

  function fieldProps(field: string) {
    const message = errors[field];
    return {
      "aria-invalid": message ? true : undefined,
      "aria-describedby": message ? `${id}-${field}-error` : undefined,
    };
  }

  function errorFor(field: string) {
    return <FieldError id={`${id}-${field}-error`} message={errors[field]} />;
  }

  return (
    <form noValidate onSubmit={handleSubmit} className="flex flex-col gap-6">
      <div role="alert" className="text-sm text-destructive empty:hidden">
        {hasUnexpectedError &&
          "The Workout could not be saved. Check your connection and try again."}
      </div>

      <Section>
        <span id={`${id}-type`} className="text-sm font-medium">
          Activity Type
        </span>
        <RadioGroup
          aria-labelledby={`${id}-type`}
          value={values.activityType}
          onValueChange={form.chooseActivityType}
          className="grid grid-cols-2 gap-2 sm:grid-cols-4"
          {...fieldProps("activity_type")}
        >
          {activityTypes.list.map((activityType) => (
            <Label
              key={activityType.key}
              htmlFor={`${id}-type-${activityType.key}`}
              className="cursor-pointer rounded-lg border p-3 has-data-[state=checked]:border-primary has-data-[state=checked]:bg-accent"
            >
              <RadioGroupItem
                id={`${id}-type-${activityType.key}`}
                value={activityType.key}
              />
              <ActivityTypeIcon
                activityType={activityType}
                className="size-4"
                style={{ color: activityType.color }}
              />
              {activityType.name}
            </Label>
          ))}
        </RadioGroup>
        {errorFor("activity_type")}

        {form.activityType?.takes_label && (
          <Field>
            <Label htmlFor={`${id}-label`}>Label</Label>
            <Input
              id={`${id}-label`}
              value={values.otherLabel}
              placeholder="e.g. Hike"
              maxLength={40}
              onChange={(event) => {
                form.setValue("otherLabel", event.target.value);
              }}
              {...fieldProps("other_label")}
            />
            {errorFor("other_label")}
          </Field>
        )}
      </Section>

      <Section>
        <Field>
          <Label htmlFor={`${id}-start`}>Date and time</Label>
          <Input
            id={`${id}-start`}
            type="datetime-local"
            required
            max={nowInZone(timeZone)}
            value={values.startLocal}
            onChange={(event) => {
              form.setValue("startLocal", event.target.value);
            }}
            className="w-fit"
            {...fieldProps("start_local")}
          />
          {errorFor("start_local")}
        </Field>

        <fieldset className="flex flex-col gap-2" {...fieldProps("duration")}>
          <legend className="mb-2 text-sm font-medium">Duration</legend>
          <div className="flex flex-wrap gap-3">
            {DURATION_PARTS.map(({ field, label }) => (
              <div key={field} className="flex w-24 flex-col gap-1">
                <Label
                  htmlFor={`${id}-${field}`}
                  className="text-xs text-muted-foreground"
                >
                  {label}
                </Label>
                <Input
                  id={`${id}-${field}`}
                  type="number"
                  inputMode="numeric"
                  min={0}
                  max={field === "hours" ? undefined : 59}
                  value={values[field]}
                  onChange={(event) => {
                    form.setValue(field, event.target.value);
                  }}
                />
              </div>
            ))}
          </div>
          {errorFor("duration")}
        </fieldset>
      </Section>

      {form.metrics.length > 0 && (
        <Section>
          {form.metrics.map((metric) => (
            <Field key={metric.key}>
              <MetricInput
                id={`${id}-metric-${metric.key}`}
                metric={metric}
                value={values.metrics[metric.key] ?? ""}
                lengthUnit={form.form.lengthUnit}
                elevationUnit={form.elevationUnit}
                onChange={(value) => {
                  form.setMetric(metric.key, value);
                }}
                onLengthUnitChange={form.setLengthUnit}
                inputProps={fieldProps(metric.key)}
              />
              {errorFor(metric.key)}
            </Field>
          ))}
        </Section>
      )}

      <Section>
        <CheckboxField
          id={`${id}-indoor`}
          label="Indoor"
          checked={form.form.indoor}
          onChange={(checked) => {
            form.setFlag("indoor", checked);
          }}
        />
        <Field>
          <Label htmlFor={`${id}-title`}>Title</Label>
          <Input
            id={`${id}-title`}
            value={values.title}
            maxLength={100}
            placeholder="Leave blank for a title like “Saturday Run”"
            onChange={(event) => {
              form.setValue("title", event.target.value);
            }}
            {...fieldProps("title")}
          />
          {errorFor("title")}
        </Field>
        <Field>
          <Label htmlFor={`${id}-description`}>Description</Label>
          <Textarea
            id={`${id}-description`}
            value={values.description}
            maxLength={2000}
            rows={4}
            onChange={(event) => {
              form.setValue("description", event.target.value);
            }}
            {...fieldProps("description")}
          />
          {errorFor("description")}
        </Field>
        <Field>
          <Label htmlFor={`${id}-location`}>Location</Label>
          <Input
            id={`${id}-location`}
            value={values.location}
            maxLength={100}
            placeholder="e.g. Boulder, CO"
            onChange={(event) => {
              form.setValue("location", event.target.value);
            }}
            {...fieldProps("location")}
          />
          {errorFor("location")}
        </Field>
      </Section>

      <Section>
        <span id={`${id}-visibility`} className="text-sm font-medium">
          Visibility
        </span>
        <RadioGroup
          aria-labelledby={`${id}-visibility`}
          value={form.form.visibility}
          onValueChange={(value) => {
            const option = VISIBILITY_OPTIONS.find((o) => o.value === value);
            if (option) form.setVisibility(option.value);
          }}
          className="flex flex-col gap-3"
        >
          {VISIBILITY_OPTIONS.map((option) => (
            <div key={option.value} className="flex items-start gap-3">
              <RadioGroupItem
                id={`${id}-visibility-${option.value}`}
                value={option.value}
                aria-describedby={`${id}-visibility-${option.value}-hint`}
                className="mt-0.5"
              />
              <div className="flex flex-col gap-1">
                <Label htmlFor={`${id}-visibility-${option.value}`}>
                  {option.label}
                </Label>
                <span
                  id={`${id}-visibility-${option.value}-hint`}
                  className="text-sm text-muted-foreground"
                >
                  {option.hint}
                </span>
              </div>
            </div>
          ))}
        </RadioGroup>
        <CheckboxField
          id={`${id}-comments`}
          label="Allow comments"
          checked={form.form.allowComments}
          onChange={(checked) => {
            form.setFlag("allowComments", checked);
          }}
        />
      </Section>

      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={isSaving}>
          {isSaving ? "Saving…" : "Save Workout"}
        </Button>
        <Button variant="outline" asChild>
          <Link to={cancelTo}>Cancel</Link>
        </Button>
      </div>
    </form>
  );
}

/**
 * One Metric's input, chosen by what the Metric measures (its `kind`), never
 * by the sport: a length takes a unit picker, elevation and heart rate a fixed unit.
 */
function MetricInput({
  id,
  metric,
  value,
  lengthUnit,
  elevationUnit,
  onChange,
  onLengthUnitChange,
  inputProps,
}: MetricInputProps) {
  const unitLabel = {
    length: null,
    elevation: elevationUnit,
    heart_rate: "bpm",
    // Read only from .FIT files, so never typed in here.
    cadence: null,
    speed: null,
  }[metric.kind];
  return (
    <>
      <Label htmlFor={id}>
        {unitLabel ? `${metric.name} (${unitLabel})` : metric.name}
      </Label>
      <div className="flex flex-wrap items-center gap-3">
        <Input
          id={id}
          type="number"
          inputMode="decimal"
          min={0}
          step="any"
          value={value}
          onChange={(event) => {
            onChange(event.target.value);
          }}
          className="w-32"
          {...inputProps}
        />
        {metric.kind === "length" && (
          <RadioGroup
            aria-label={`${metric.name} unit`}
            value={lengthUnit}
            onValueChange={(unit) => {
              const chosen = LENGTH_UNITS.find((u) => u === unit);
              if (chosen) onLengthUnitChange(chosen);
            }}
            className="flex gap-1"
          >
            {LENGTH_UNITS.map((unit) => (
              <Label
                key={unit}
                htmlFor={`${id}-${unit}`}
                className="cursor-pointer rounded-md border px-2 py-1.5 has-data-[state=checked]:border-primary has-data-[state=checked]:bg-accent"
              >
                <RadioGroupItem
                  id={`${id}-${unit}`}
                  value={unit}
                  className="sr-only"
                />
                {unit}
              </Label>
            ))}
          </RadioGroup>
        )}
      </div>
    </>
  );
}

function CheckboxField({ id, label, checked, onChange }: CheckboxFieldProps) {
  return (
    <div className="flex items-center gap-2">
      <Checkbox
        id={id}
        checked={checked}
        onCheckedChange={(state) => {
          onChange(state === true);
        }}
      />
      <Label htmlFor={id}>{label}</Label>
    </div>
  );
}

function Section({ children }: { children: ReactNode }) {
  return (
    <div className="flex flex-col gap-4 rounded-xl border bg-card p-4 sm:p-6">
      {children}
    </div>
  );
}

function Field({ children }: { children: ReactNode }) {
  return <div className="flex flex-col gap-2">{children}</div>;
}

function FieldError({ id, message }: { id: string; message?: string }) {
  if (!message) return null;
  return (
    <p id={id} className={cn("text-sm text-destructive")}>
      {message}
    </p>
  );
}

const DURATION_PARTS = [
  { field: "hours", label: "Hours" },
  { field: "minutes", label: "Minutes" },
  { field: "seconds", label: "Seconds" },
] as const;

const LENGTH_UNITS: readonly LengthUnit[] = ["m", "km", "yd", "mi"];

const VISIBILITY_OPTIONS: readonly {
  value: Visibility;
  label: string;
  hint: string;
}[] = [
  {
    value: "everyone",
    label: "Everyone",
    hint: "Any signed-in User can see it.",
  },
  {
    value: "followers",
    label: "Followers",
    hint: "Only you and your Followers can see it.",
  },
  { value: "only_me", label: "Only Me", hint: "Only you can see it." },
];

type Metric = components["schemas"]["Metric"];
type Visibility = components["schemas"]["VisibilityEnum"];

interface ManualEntryFormProps {
  activityTypes: ActivityTypes;
  units: UnitSystem;
  timeZone: string;
  workout?: Workout;
  defaultVisibility: Visibility;
  serverErrors: FieldErrors;
  hasUnexpectedError: boolean;
  isSaving: boolean;
  /** Where Cancel goes. */
  cancelTo: string;
  onSubmit: (request: ManualEntryRequest) => void;
}

interface MetricInputProps {
  id: string;
  metric: Metric;
  value: string;
  lengthUnit: LengthUnit;
  elevationUnit: string;
  onChange: (value: string) => void;
  onLengthUnitChange: (unit: LengthUnit) => void;
  inputProps: { "aria-invalid"?: boolean; "aria-describedby"?: string };
}

interface CheckboxFieldProps {
  id: string;
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}
