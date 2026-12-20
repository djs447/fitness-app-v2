import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import { buildWorkout, serveSignedInSession } from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

function serveFeed(pages: ReturnType<typeof buildWorkout>[][]) {
  server.use(
    http.get("/api/workouts/feed/", ({ request }) => {
      const cursor = new URL(request.url).searchParams.get("cursor");
      const index = cursor ? Number(cursor) : 0;
      const next =
        index + 1 < pages.length
          ? `http://localhost/api/workouts/feed/?cursor=${String(index + 1)}`
          : null;
      return HttpResponse.json({ next, results: pages[index] ?? [] });
    }),
  );
}

describe("Feed", () => {
  it("shows the viewer's own Workouts as cards", async () => {
    // FR-FEED-002
    serveSignedInSession();
    serveFeed([[buildWorkout({ title: "Morning Run" })]]);

    renderRoutes(routes, "/");

    expect(
      await screen.findByRole("article", { name: "Morning Run" }),
    ).toBeInTheDocument();
  });

  it("loads the next page when asked", async () => {
    // FR-FEED-004
    serveSignedInSession();
    serveFeed([
      [buildWorkout({ title: "First page" })],
      [buildWorkout({ title: "Second page" })],
    ]);
    const user = userEvent.setup();

    renderRoutes(routes, "/");
    await screen.findByRole("article", { name: "First page" });
    await user.click(
      screen.getByRole("button", { name: "Load more Workouts" }),
    );

    expect(
      await screen.findByRole("article", { name: "Second page" }),
    ).toBeInTheDocument();
  });

  it("prompts a viewer with an empty Feed to enter a Workout", async () => {
    serveSignedInSession();
    serveFeed([[]]);

    renderRoutes(routes, "/");

    expect(
      await screen.findByRole("link", { name: "Enter a Workout" }),
    ).toHaveAttribute("href", "/workouts/new");
  });
});
