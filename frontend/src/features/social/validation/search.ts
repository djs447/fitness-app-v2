import { z } from "zod";

/** The shortest search the API accepts (FR-SOC-009). */
export const SEARCH_MIN_LENGTH = 2;

/** A search for other Users by Username or display name. */
export const searchSchema = z
  .string()
  .trim()
  .min(
    SEARCH_MIN_LENGTH,
    `Enter at least ${String(SEARCH_MIN_LENGTH)} characters.`,
  )
  .max(150, "Enter at most 150 characters.");
