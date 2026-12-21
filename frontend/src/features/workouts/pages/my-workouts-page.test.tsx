import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import {
  buildWorkout,
  currentUser,
  serveSignedInSession,
} from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

function serveMyWorkouts(pages: ReturnType<typeof buildWorkout>[][]) {
  server.use(
    http.get("/api/workouts/mine/", ({ request }) => {
      const cursor = new URL(request.url).searchParams.get("cursor");
      const index = cursor ? Number(cursor) : 0;
      const next =
        index + 1 < pages.length
          ? `http://localhost/api/workouts/mine/?cursor=${String(index + 1)}`
          : null;
      return HttpResponse.json({ next, results: pages[index] ?? [] });
    }),
  );
}

describe("My Workouts", () => {
  it("shows each Workout as a card with its quick Metrics", async () => {
    // FR-FEED-005, FR-FEED-008
    serveSignedInSession();
    serveMyWorkouts([
      [
        buildWorkout({
          title: "Morning Run",
          distance: 5000,
          duration: 1500,
          location: "Boulder, CO",
          start_time: "2026-07-04T13:30:00Z",
          time_zone: "America/Denver",
        }),
      ],
    ]);

    renderRoutes(routes, "/workouts");

    const card = await screen.findByRole("article", { name: "Morning Run" });
    expect(within(card).getByText("Sam Runner")).toBeInTheDocument();
    expect(within(card).getByText("Run")).toBeInTheDocument();
    expect(within(card).getByText("Boulder, CO")).toBeInTheDocument();
    expect(within(card).getByText("5.00 km")).toBeInTheDocument();
    expect(within(card).getByText("5:00 /km")).toBeInTheDocument();
    expect(within(card).getByText("25:00")).toBeInTheDocument();
    // Shown in the Workout's own zone (Denver), not the browser's (FR-MET-008).
    expect(within(card).getByText(/7:30\sAM/)).toBeInTheDocument();
    expect(
      within(card).getByRole("link", { name: "Morning Run" }),
    ).toHaveAttribute("href", expect.stringMatching(/^\/workouts\/\d+$/));
  });

  it("shows distances in the viewer's units", async () => {
    // FR-MET-007
    serveSignedInSession({ ...currentUser, units: "imperial" });
    serveMyWorkouts([
      [
        buildWorkout({
          title: "Pool",
          activity_type: "swim",
          distance: 2743.2,
        }),
      ],
    ]);

    renderRoutes(routes, "/workouts");

    const card = await screen.findByRole("article", { name: "Pool" });
    expect(within(card).getByText("3,000 yd")).toBeInTheDocument();
  });

  it("falls back to the Username when the owner has no display name", async () => {
    serveSignedInSession();
    serveMyWorkouts([
      [
        buildWorkout({
          title: "Unnamed",
          owner: { id: 1, username: "runner", display_name: "" },
        }),
      ],
    ]);

    renderRoutes(routes, "/workouts");

    const card = await screen.findByRole("article", { name: "Unnamed" });
    expect(within(card).getByText("runner")).toBeInTheDocument();
  });

  it("loads the next page when asked", async () => {
    // FR-FEED-004
    serveSignedInSession();
    serveMyWorkouts([
      [buildWorkout({ title: "First page" })],
      [buildWorkout({ title: "Second page" })],
    ]);
    const user = userEvent.setup();

    renderRoutes(routes, "/workouts");
    await screen.findByRole("article", { name: "First page" });
    await user.click(
      screen.getByRole("button", { name: "Load more Workouts" }),
    );

    expect(
      await screen.findByRole("article", { name: "Second page" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Load more Workouts" }),
    ).not.toBeInTheDocument();
  });

  it("prompts a User with no Workouts to enter one", async () => {
    serveSignedInSession();
    serveMyWorkouts([[]]);

    renderRoutes(routes, "/workouts");

    expect(
      await screen.findByRole("link", { name: "Enter a Workout" }),
    ).toHaveAttribute("href", "/workouts/new");
  });
});

describe("Upload placeholders", () => {
  it("watches a Processing upload until it is Ready", async () => {
    // FR-WKT-001, FR-WKT-008
    serveSignedInSession();
    const processing = buildWorkout({
      processing_status: "processing",
      source: "fit_upload",
      activity_type: null,
      title: "",
    });
    const ready = {
      ...processing,
      processing_status: "ready" as const,
      activity_type: "run" as const,
      title: "Saturday Run",
    };
    let isReady = false;
    let detailReads = 0;
    server.use(
      http.get("/api/workouts/mine/", () =>
        HttpResponse.json({
          next: null,
          results: [isReady ? ready : processing],
        }),
      ),
      http.get(`/api/workouts/${String(processing.id)}/`, () => {
        detailReads += 1;
        // Ready from the second look on.
        if (detailReads >= 2) isReady = true;
        return HttpResponse.json(isReady ? ready : processing);
      }),
    );
    renderRoutes(routes, "/workouts");

    expect(
      await screen.findByRole("heading", { name: "Processing your .FIT file" }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole(
        "article",
        { name: "Saturday Run" },
        { timeout: 6000 },
      ),
    ).toBeInTheDocument();
  }, 10000);

  it("shows a Failed upload's reason, its duplicate and Delete", async () => {
    // FR-WKT-005, FR-WKT-009
    serveSignedInSession();
    const failed = buildWorkout({
      processing_status: "failed",
      source: "fit_upload",
      activity_type: null,
      title: "",
      failure_reason: "You have already uploaded this Workout.",
      duplicate_of: 42,
    });
    let deleted = false;
    server.use(
      http.get("/api/workouts/mine/", () =>
        HttpResponse.json({ next: null, results: deleted ? [] : [failed] }),
      ),
      http.delete(`/api/workouts/${String(failed.id)}/`, () => {
        deleted = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/workouts");

    const card = await screen.findByRole("article", { name: "Upload failed" });
    expect(
      within(card).getByText("You have already uploaded this Workout."),
    ).toBeInTheDocument();
    expect(
      within(card).getByRole("link", { name: "View the existing Workout" }),
    ).toHaveAttribute("href", "/workouts/42");
    await user.click(within(card).getByRole("button", { name: "Delete" }));
    await user.click(
      await screen.findByRole("button", { name: "Delete Workout" }),
    );

    expect(
      await screen.findByText("You have no Workouts yet."),
    ).toBeInTheDocument();
  });
});
