import type { RouteObject } from "react-router";

import { RequireSignedIn } from "@/features/auth/components/require-signed-in";
import { SignInPage } from "@/features/auth/pages/sign-in-page";
import { FeedPage } from "@/features/feed/pages/feed-page";
import { RouteErrorPage } from "@/shared/components/route-error-page";

/**
 * The one route table. Only sign-up, sign-in, Email verification and password
 * reset are public; every other route sits under RequireSignedIn (FR-AUTH-009).
 */
export const routes: RouteObject[] = [
  {
    errorElement: <RouteErrorPage />,
    children: [
      { path: "/sign-in", element: <SignInPage /> },
      {
        element: <RequireSignedIn />,
        children: [{ path: "/", element: <FeedPage /> }],
      },
    ],
  },
];
