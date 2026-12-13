import { isRouteErrorResponse, Link, useRouteError } from "react-router";

import { PageShell } from "./page-shell";

/** Error boundary for the route table: 404s and unexpected failures land here. */
export function RouteErrorPage() {
  const error = useRouteError();
  const isNotFound = isRouteErrorResponse(error) && error.status === 404;

  return (
    <PageShell title={isNotFound ? "Page not found" : "Something went wrong"}>
      <p className="text-muted-foreground">
        {isNotFound
          ? "There is nothing at this address."
          : "The page could not be shown. Try again in a moment."}
      </p>
      <Link className="text-primary underline underline-offset-4" to="/">
        Go to the Feed
      </Link>
    </PageShell>
  );
}
