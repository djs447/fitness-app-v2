import { isRouteErrorResponse, Link, useRouteError } from "react-router";

import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { PageShell } from "@/shared/components/page-shell";
import { SiteFrame } from "@/shared/components/site-frame";

import { AppHeader } from "./layouts/app-header";
import { PublicHeader } from "./layouts/public-header";

/**
 * Error boundary for the route table: 404s and unexpected failures land here.
 * It sits outside both layouts, so it picks the header from the session.
 */
export function RouteErrorPage() {
  const error = useRouteError();
  const { data: currentUser } = useCurrentUser();
  const isNotFound = isRouteErrorResponse(error) && error.status === 404;

  return (
    <SiteFrame header={currentUser ? <AppHeader /> : <PublicHeader />}>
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
    </SiteFrame>
  );
}
