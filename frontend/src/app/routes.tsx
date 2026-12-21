import type { RouteObject } from "react-router";

import { RequireSignedIn } from "@/features/auth/components/require-signed-in";
import { RegisterPage } from "@/features/auth/pages/register-page";
import { SignInPage } from "@/features/auth/pages/sign-in-page";
import { FeedPage } from "@/features/feed/pages/feed-page";
import { SettingsPage } from "@/features/settings/pages/settings-page";
import { FindPeoplePage } from "@/features/social/pages/find-people-page";
import { EditWorkoutPage } from "@/features/workouts/pages/edit-workout-page";
import { MyWorkoutsPage } from "@/features/workouts/pages/my-workouts-page";
import { NewWorkoutPage } from "@/features/workouts/pages/new-workout-page";
import { UploadWorkoutPage } from "@/features/workouts/pages/upload-workout-page";
import { WorkoutPage } from "@/features/workouts/pages/workout-page";

import { AppLayout } from "./layouts/app-layout";
import { PublicLayout } from "./layouts/public-layout";
import { RouteErrorPage } from "./route-error-page";

/**
 * The one route table. Only sign-up, sign-in, Email verification and password
 * reset are public, in the visitor layout; every other route sits under
 * RequireSignedIn (FR-AUTH-009), in the signed-in layout.
 */
export const routes: RouteObject[] = [
  {
    errorElement: <RouteErrorPage />,
    children: [
      {
        element: <PublicLayout />,
        children: [
          { path: "/sign-in", element: <SignInPage /> },
          { path: "/register", element: <RegisterPage /> },
        ],
      },
      {
        element: <RequireSignedIn />,
        children: [
          {
            element: <AppLayout />,
            children: [
              { path: "/", element: <FeedPage /> },
              { path: "/workouts", element: <MyWorkoutsPage /> },
              { path: "/workouts/new", element: <NewWorkoutPage /> },
              { path: "/workouts/upload", element: <UploadWorkoutPage /> },
              { path: "/workouts/:workoutId", element: <WorkoutPage /> },
              {
                path: "/workouts/:workoutId/edit",
                element: <EditWorkoutPage />,
              },
              { path: "/people", element: <FindPeoplePage /> },
              { path: "/settings", element: <SettingsPage /> },
            ],
          },
        ],
      },
    ],
  },
];
