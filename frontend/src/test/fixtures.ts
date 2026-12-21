import { http, HttpResponse } from "msw";

import type { components } from "@/api/schema";

import { server } from "./server";

/** The signed-in User every page test runs as, unless it says otherwise. */
export const currentUser: CurrentUser = {
  id: 1,
  username: "runner",
  display_name: "Sam Runner",
  units: "metric",
  default_visibility: "followers",
};

const DISTANCE: Metric = {
  key: "distance",
  name: "Distance",
  kind: "length",
  manual_entry: true,
  hidden_when_indoor: false,
};
const ELEVATION_GAIN: Metric = {
  key: "elevation_gain",
  name: "Elevation Gain",
  kind: "elevation",
  manual_entry: true,
  hidden_when_indoor: true,
};
const AVERAGE_HEART_RATE: Metric = {
  key: "average_heart_rate",
  name: "Average heart rate",
  kind: "heart_rate",
  manual_entry: true,
  hidden_when_indoor: false,
};

/** The launch Activity Types, as GET /api/workouts/activity-types/ serves them. */
export const activityTypes: ActivityType[] = [
  {
    key: "run",
    cadence_unit: "spm",
    name: "Run",
    takes_label: false,
    color: "#16a34a",
    icon: "footprints",
    metrics: [DISTANCE, ELEVATION_GAIN, AVERAGE_HEART_RATE],
    speed_display: "pace",
    distance_units: { metric: "km", imperial: "mi" },
    pace_distance: 1,
  },
  {
    key: "swim",
    cadence_unit: "strokes/min",
    name: "Swim",
    takes_label: false,
    color: "#2563eb",
    icon: "waves",
    metrics: [DISTANCE, AVERAGE_HEART_RATE],
    speed_display: "pace",
    distance_units: { metric: "m", imperial: "yd" },
    pace_distance: 100,
  },
  {
    key: "ride",
    cadence_unit: "rpm",
    name: "Ride",
    takes_label: false,
    color: "#dc2626",
    icon: "bike",
    metrics: [DISTANCE, ELEVATION_GAIN, AVERAGE_HEART_RATE],
    speed_display: "speed",
    distance_units: { metric: "km", imperial: "mi" },
    pace_distance: 1,
  },
  {
    key: "other",
    cadence_unit: "rpm",
    name: "Other",
    takes_label: true,
    color: "#6b7280",
    icon: "activity",
    metrics: [DISTANCE, ELEVATION_GAIN, AVERAGE_HEART_RATE],
    speed_display: "speed",
    distance_units: { metric: "km", imperial: "mi" },
    pace_distance: 1,
  },
];

let nextWorkoutId = 100;

/** Builds a Ready Manual Entry Run owned by the current User, with any changes. */
export function buildWorkout(overrides: Partial<Workout> = {}): Workout {
  nextWorkoutId += 1;
  return {
    id: nextWorkoutId,
    owner: {
      id: currentUser.id,
      username: currentUser.username,
      display_name: currentUser.display_name,
    },
    activity_type: "run",
    other_label: "",
    title: "Morning Run",
    description: "Easy loop by the river.",
    start_local: "2026-07-04T07:30:00",
    start_time: "2026-07-04T13:30:00Z",
    time_zone: "America/Denver",
    duration: 1500,
    distance: 5000,
    elevation_gain: 40,
    average_heart_rate: 150,
    indoor: false,
    visibility: "followers",
    allow_comments: true,
    location: "Boulder, CO",
    equipment: "",
    source: "manual_entry",
    processing_status: "ready",
    max_heart_rate: null,
    average_cadence: null,
    max_speed: null,
    failure_reason: "",
    duplicate_of: null,
    hide_route: false,
    has_route: false,
    like_count: 0,
    comment_count: 0,
    viewer_has_liked: false,
    ...overrides,
  };
}

let nextUserId = 500;

/** Builds another User as search results and Follow buttons see them, with any changes. */
export function buildUserSummary(
  overrides: Partial<UserSummary> = {},
): UserSummary {
  nextUserId += 1;
  return {
    id: nextUserId,
    username: `athlete${String(nextUserId)}`,
    display_name: "",
    follow_state: "not_following",
    ...overrides,
  };
}

let nextCommentId = 900;

/** Builds a Comment by another User that the viewer may not delete, with any changes. */
export function buildComment(overrides: Partial<Comment> = {}): Comment {
  nextCommentId += 1;
  return {
    id: nextCommentId,
    author: { id: 2, username: "other", display_name: "" },
    body: "Great effort!",
    created_at: "2026-07-04T15:00:00Z",
    can_delete: false,
    ...overrides,
  };
}

/**
 * Serves a signed-in session, the CSRF cookie, the Activity Types, an empty
 * Feed, no pending Follow Requests and no unread Notifications.
 */
export function serveSignedInSession(user: CurrentUser = currentUser) {
  server.use(
    http.get("/api/accounts/me/", () => HttpResponse.json(user)),
    http.get(
      "/api/accounts/csrf/",
      () => new HttpResponse(null, { status: 204 }),
    ),
    http.get("/api/workouts/activity-types/", () =>
      HttpResponse.json(activityTypes),
    ),
    // Signed-in Users land on the Feed; tests that look at it serve their own.
    http.get("/api/workouts/feed/", () =>
      HttpResponse.json({ next: null, results: [] }),
    ),
    // The header asks on every signed-in page; tests of the Followers menu serve their own.
    http.get("/api/social/follow-requests/", () =>
      HttpResponse.json({ count: 0, results: [] }),
    ),
    // The bell asks on every signed-in page; tests of the bell serve their own.
    http.get("/api/interactions/notifications/unread-count/", () =>
      HttpResponse.json({ unread_count: 0 }),
    ),
  );
}

type ActivityType = components["schemas"]["ActivityType"];
type Comment = components["schemas"]["Comment"];
type CurrentUser = components["schemas"]["CurrentUser"];
type Metric = components["schemas"]["Metric"];
type UserSummary = components["schemas"]["UserSummary"];
type Workout = components["schemas"]["Workout"];
