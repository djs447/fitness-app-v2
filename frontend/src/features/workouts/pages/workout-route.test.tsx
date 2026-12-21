import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { routes } from "@/app/routes";
import { buildWorkout, serveSignedInSession } from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

// MapLibre draws with WebGL, which the test DOM lacks; record how it is set up.
const maps = vi.hoisted(() => ({ created: [] as Record<string, unknown>[] }));
vi.mock("maplibre-gl", () => {
  class FakeMap {
    constructor(options: Record<string, unknown>) {
      maps.created.push(options);
    }
    on(event: string, handler: () => void) {
      if (event === "load") handler();
      return this;
    }
    addSource() {
      return this;
    }
    addLayer() {
      return this;
    }
    remove() {
      return undefined;
    }
  }
  class LngLatBounds {
    extend() {
      return this;
    }
  }
  return { Map: FakeMap, LngLatBounds };
});

const POINTS = [
  [40.015, -105.27],
  [40.016, -105.269],
  [40.017, -105.268],
];

function serveUpload(overrides: Partial<ReturnType<typeof buildWorkout>> = {}) {
  const workout = buildWorkout({
    title: "Trail run",
    source: "fit_upload",
    has_route: true,
    ...overrides,
  });
  server.use(
    http.get(`/api/workouts/${String(workout.id)}/`, () =>
      HttpResponse.json(workout),
    ),
    http.get(`/api/workouts/${String(workout.id)}/route/`, () =>
      HttpResponse.json({ points: POINTS }),
    ),
    http.get(`/api/workouts/${String(workout.id)}/metric-series/`, () =>
      HttpResponse.json({
        elapsed: [0, 60, 120],
        speed: [4, 5, 2.5],
        heart_rate: [140, 160, 150],
        cadence: null,
      }),
    ),
    http.get(`/api/interactions/workouts/${String(workout.id)}/comments/`, () =>
      HttpResponse.json({ next: null, previous: null, results: [] }),
    ),
  );
  return workout;
}

beforeEach(() => {
  maps.created.length = 0;
});

describe("Route map", () => {
  it("draws the Route over OpenStreetMap tiles, within their usage policy", async () => {
    // FR-MET-005
    serveSignedInSession();
    const workout = serveUpload();
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    expect(
      await screen.findByRole("region", { name: "Route map" }),
    ).toBeInTheDocument();
    // The map is made once the Route's points arrive.
    await waitFor(() => {
      expect(maps.created).toHaveLength(1);
    });
    const options = maps.created[0] as {
      style: { sources: { osm: { tiles: string[]; attribution: string } } };
      attributionControl: { compact: boolean };
    };
    expect(options.style.sources.osm.tiles).toEqual([
      "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    ]);
    expect(options.style.sources.osm.attribution).toContain("OpenStreetMap");
    // ADR-0004: the credit stays shown, never collapsed.
    expect(options.attributionControl.compact).toBe(false);
  });

  it("shows no map when the viewer is not shown a Route", async () => {
    // FR-MET-006
    serveSignedInSession();
    const workout = serveUpload({ has_route: false });
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await screen.findByRole("heading", { name: "Trail run" });
    expect(
      screen.queryByRole("region", { name: "Route map" }),
    ).not.toBeInTheDocument();
    expect(maps.created).toEqual([]);
  });

  it("tells the owner their hidden Route is kept from others", async () => {
    // FR-WKT-025
    serveSignedInSession();
    const workout = serveUpload({ hide_route: true });
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    const map = await screen.findByRole("region", { name: "Route map" });
    expect(within(map).getByText("Hidden from others")).toBeInTheDocument();
  });

  it("lets the owner hide the Route when editing", async () => {
    // FR-WKT-025
    serveSignedInSession();
    const workout = serveUpload();
    let sent: Record<string, unknown> | undefined;
    server.use(
      http.patch(
        `/api/workouts/${String(workout.id)}/`,
        async ({ request }) => {
          sent = (await request.json()) as Record<string, unknown>;
          return HttpResponse.json({ ...workout, hide_route: true });
        },
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, `/workouts/${String(workout.id)}/edit`);

    await user.click(
      await screen.findByRole("checkbox", { name: "Hide Route" }),
    );
    await user.click(screen.getByRole("button", { name: "Save Workout" }));

    await screen.findByRole("heading", { name: "Trail run" });
    expect(sent).toMatchObject({ hide_route: true });
  });
});

describe("Metric charts", () => {
  it("charts each recorded Metric, with a text summary of it", async () => {
    // FR-MET-004
    serveSignedInSession();
    const workout = serveUpload();
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    const pace = await screen.findByRole("figure", { name: "Pace" });
    // A Run shows pace. The average comes from average speed (3.83 m/s), not
    // from averaging the paces; 5 m/s is 3:20 /km and 2.5 m/s is 6:40 /km.
    expect(
      within(pace).getByText(
        "Average 4:21 /km, best 3:20 /km, slowest 6:40 /km",
      ),
    ).toBeInTheDocument();
    const heartRate = screen.getByRole("figure", { name: "Heart rate" });
    expect(
      within(heartRate).getByText(
        "Average 150 bpm, highest 160 bpm, lowest 140 bpm",
      ),
    ).toBeInTheDocument();
    // Cadence was not recorded, so it has no chart.
    expect(
      screen.queryByRole("figure", { name: "Cadence" }),
    ).not.toBeInTheDocument();
  });
});

describe("Route thumbnail", () => {
  it("shows on a Workout Card only when the Route is shown", async () => {
    // FR-FEED-005
    serveSignedInSession();
    const shown = buildWorkout({ title: "With route", has_route: true });
    const hidden = buildWorkout({ title: "Without route", has_route: false });
    server.use(
      http.get("/api/workouts/feed/", () =>
        HttpResponse.json({ next: null, results: [shown, hidden] }),
      ),
    );
    renderRoutes(routes, "/");

    const card = await screen.findByRole("article", { name: "With route" });
    const image = within(card).getByRole("img", {
      name: "Route of With route",
    });
    expect(image).toHaveAttribute(
      "src",
      `/api/workouts/${String(shown.id)}/route/thumbnail/`,
    );
    expect(image).toHaveAttribute("loading", "lazy");
    expect(
      within(
        screen.getByRole("article", { name: "Without route" }),
      ).queryByRole("img"),
    ).not.toBeInTheDocument();
  });
});
