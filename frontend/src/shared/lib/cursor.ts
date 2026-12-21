/** Reads the cursor out of a paged list's `next` link, for the page after it. */
export function cursorOf(next: string | null | undefined) {
  if (!next) return undefined;
  return new URL(next, location.origin).searchParams.get("cursor") ?? undefined;
}
