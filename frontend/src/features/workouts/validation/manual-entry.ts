import { z } from "zod";

/**
 * Checks a Manual Entry before it is sent (FR-WKT-010). The server checks
 * again and is authoritative; this only saves a round trip for plain mistakes.
 * Each message is keyed by the API field it belongs to, so client and server
 * errors show in the same place.
 *
 * @param nowLocal - The current time in the Workout's zone, as `YYYY-MM-DDTHH:mm`.
 */
export function validateManualEntry(
  values: ManualEntryValues,
  nowLocal: string,
): FieldErrors {
  const result = manualEntrySchema(nowLocal).safeParse(values);
  if (result.success) return {};
  const errors: FieldErrors = {};
  for (const issue of result.error.issues) {
    const field = apiFieldOf(issue.path);
    errors[field] ??= issue.message;
  }
  return errors;
}

function manualEntrySchema(nowLocal: string) {
  return z
    .object({
      activityType: z.string().min(1, "Choose an Activity Type."),
      otherLabel: z.string().max(40, "Keep the label to 40 characters."),
      title: z.string().max(100, "Keep the title to 100 characters."),
      description: z
        .string()
        .max(2000, "Keep the description to 2,000 characters."),
      location: z.string().max(100, "Keep the location to 100 characters."),
      startLocal: z
        .string()
        .min(1, "Enter when the Workout started.")
        .refine(
          (start) => start <= nowLocal,
          "A Workout cannot start in the future.",
        ),
      hours: wholeNumber,
      minutes: wholeNumber.refine(
        (value) => Number(value) < 60,
        "Minutes run from 0 to 59.",
      ),
      seconds: wholeNumber.refine(
        (value) => Number(value) < 60,
        "Seconds run from 0 to 59.",
      ),
      metrics: z.record(
        z.string(),
        z
          .string()
          .refine(
            (value) => value === "" || Number(value) >= 0,
            "Enter a number of 0 or more.",
          ),
      ),
    })
    .refine(
      ({ hours, minutes, seconds }) =>
        Number(hours) * 3600 + Number(minutes) * 60 + Number(seconds) > 0,
      { error: "Enter how long the Workout lasted.", path: ["duration"] },
    );
}

const wholeNumber = z
  .string()
  .refine(
    (value) => value === "" || /^\d+$/.test(value),
    "Enter a whole number.",
  );

function apiFieldOf(path: readonly PropertyKey[]) {
  const [first, second] = path;
  // A Metric's key is already its API field name.
  if (first === "metrics" && typeof second === "string") return second;
  return API_FIELDS[String(first)] ?? String(first);
}

const API_FIELDS: Record<string, string> = {
  activityType: "activity_type",
  otherLabel: "other_label",
  startLocal: "start_local",
  hours: "duration",
  minutes: "duration",
  seconds: "duration",
};

/** The Manual Entry form's values, as typed. Metric values are keyed by Metric key. */
export interface ManualEntryValues {
  activityType: string;
  otherLabel: string;
  title: string;
  description: string;
  startLocal: string;
  hours: string;
  minutes: string;
  seconds: string;
  metrics: Record<string, string>;
  location: string;
}

/** Messages keyed by API field name. */
export type FieldErrors = Partial<Record<string, string>>;
