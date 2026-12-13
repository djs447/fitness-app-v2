import { Navigate, Outlet, useLocation } from "react-router";

import { useCurrentUser } from "../hooks/use-current-user";

/**
 * Renders its child routes for a signed-in User and sends visitors to sign-in
 * (FR-AUTH-009). A convenience only: the API refuses visitors on its own.
 */
export function RequireSignedIn() {
  const location = useLocation();
  const { data: currentUser, isPending, isError, error } = useCurrentUser();

  if (isPending) return <p role="status">Loading…</p>;
  // Unexpected failures go to the route's error boundary.
  if (isError) throw error;
  if (!currentUser)
    return <Navigate to="/sign-in" replace state={{ from: location }} />;
  return <Outlet />;
}
