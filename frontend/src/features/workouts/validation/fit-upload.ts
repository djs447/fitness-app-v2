import { z } from "zod";

/** The largest .FIT file accepted (FR-WKT-006). */
export const FIT_MAX_BYTES = 25 * 1024 * 1024;

/**
 * A file chosen for FIT Upload: a .FIT file of at most 25 MB (FR-WKT-006).
 * The server checks the file's contents again and is authoritative.
 */
export const fitUploadSchema = z
  .custom<File>(isFileLike, { error: "Choose a .FIT file to upload." })
  .refine((file) => file.name.toLowerCase().endsWith(".fit"), {
    error: "That is not a .FIT file.",
  })
  .refine((file) => file.size <= FIT_MAX_BYTES, {
    error: "That file is larger than 25 MB.",
  });

/** Whether a value is a chosen file: anything with a name and a size, as File has. */
function isFileLike(value: unknown): value is File {
  return (
    typeof value === "object" &&
    value !== null &&
    "name" in value &&
    typeof value.name === "string" &&
    value.name !== "" &&
    "size" in value &&
    typeof value.size === "number"
  );
}
