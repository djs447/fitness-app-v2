import { z } from "zod";

/** The longest Comment allowed (FR-INT-003). */
export const COMMENT_MAX_LENGTH = 500;

/** A Comment's text: 1 to 500 characters once trimmed (FR-INT-003). */
export const commentSchema = z
  .string()
  .trim()
  .min(1, "Write something to Comment.")
  .max(
    COMMENT_MAX_LENGTH,
    `A Comment is at most ${String(COMMENT_MAX_LENGTH)} characters.`,
  );
