import { useLocation } from "react-router";

/**
 * Announces the outcome of the action that led here, e.g. "Workout saved.",
 * passed as `{ notice }` in the navigation state.
 */
export function PageNotice() {
  const notice = noticeFrom(useLocation().state);
  return (
    <div role="status" className="empty:hidden">
      {notice && (
        <p className="rounded-md border bg-muted px-4 py-3 text-sm">{notice}</p>
      )}
    </div>
  );
}

function noticeFrom(state: unknown) {
  if (typeof state !== "object" || state === null || !("notice" in state))
    return null;
  return typeof state.notice === "string" ? state.notice : null;
}
