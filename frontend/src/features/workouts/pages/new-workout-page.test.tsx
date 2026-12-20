import { fireEvent, screen, within } from "@testing-library/react";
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

async function openForm() {
  const user = userEvent.setup();
  const rendered = renderRoutes(routes, "/workouts/new");
  await screen.findByRole("button", { name: "Save Workout" });
  return { user, ...rendered };
}

function captureCreate() {
  const sent: { body?: Record<string, unknown> } = {};
  server.use(
    http.post("/api/workouts/", async ({ request }) => {
      sent.body = (await request.json()) as Record<string, unknown>;
      return HttpResponse.json(buildWorkout(), { status: 201 });
    }),
    http.get("/api/workouts/mine/", () =>
      HttpResponse.json({ next: null, results: [] }),
    ),
  );
  return sent;
}

function setStart(value: string) {
  fireEvent.change(screen.getByLabelText("Date and time"), {
    target: { value },
  });
}

describe("Manual Entry form", () => {
  it("offers every Activity Type from the definitions", async () => {
    // FR-MET-001
    serveSignedInSession();
    await openForm();

    const types = screen.getByRole("radiogroup", { name: "Activity Type" });
    expect(within(types).getAllByRole("radio")).toHaveLength(4);
    for (const name of ["Run", "Swim", "Ride", "Other"])
      expect(within(types).getByRole("radio", { name })).toBeInTheDocument();
  });

  it("hides Elevation Gain for a Swim", async () => {
    serveSignedInSession();
    const { user } = await openForm();

    await user.click(screen.getByRole("radio", { name: "Run" }));
    expect(screen.getByLabelText(/Elevation Gain/)).toBeInTheDocument();

    await user.click(screen.getByRole("radio", { name: "Swim" }));
    expect(screen.queryByLabelText(/Elevation Gain/)).not.toBeInTheDocument();
  });

  it("hides Elevation Gain for an Indoor Workout", async () => {
    serveSignedInSession();
    const { user } = await openForm();

    await user.click(screen.getByRole("radio", { name: "Ride" }));
    await user.click(screen.getByRole("checkbox", { name: "Indoor" }));

    expect(screen.queryByLabelText(/Elevation Gain/)).not.toBeInTheDocument();
  });

  it("asks for a label only when the Activity Type takes one", async () => {
    serveSignedInSession();
    const { user } = await openForm();

    await user.click(screen.getByRole("radio", { name: "Run" }));
    expect(screen.queryByLabelText("Label")).not.toBeInTheDocument();

    await user.click(screen.getByRole("radio", { name: "Other" }));
    expect(screen.getByLabelText("Label")).toBeInTheDocument();
  });

  it("starts distance in the Activity Type's unit for the User's units", async () => {
    serveSignedInSession({ ...currentUser, units: "imperial" });
    const { user } = await openForm();

    await user.click(screen.getByRole("radio", { name: "Run" }));
    expect(screen.getByRole("radio", { name: "mi" })).toBeChecked();

    await user.click(screen.getByRole("radio", { name: "Swim" }));
    expect(screen.getByRole("radio", { name: "yd" })).toBeChecked();
  });

  it("pre-selects the User's Default Visibility", async () => {
    // FR-SOC-005
    serveSignedInSession({ ...currentUser, default_visibility: "only_me" });
    await openForm();

    expect(screen.getByRole("radio", { name: /Only Me/ })).toBeChecked();
  });

  it("sends the Workout in SI units with the browser's time zone", async () => {
    // FR-WKT-010, C-006
    serveSignedInSession();
    const sent = captureCreate();
    const { user, router } = await openForm();

    await user.click(screen.getByRole("radio", { name: "Run" }));
    setStart("2026-07-04T07:30");
    await user.type(screen.getByLabelText("Hours"), "1");
    await user.type(screen.getByLabelText("Minutes"), "2");
    await user.type(screen.getByLabelText("Seconds"), "3");
    await user.type(screen.getByLabelText("Distance"), "3.1");
    await user.click(screen.getByRole("radio", { name: "mi" }));
    await user.type(screen.getByLabelText(/Elevation Gain/), "100");
    await user.type(screen.getByLabelText("Title"), "Track day");
    await user.type(screen.getByLabelText("Location"), "Boulder, CO");
    await user.click(screen.getByRole("radio", { name: /Everyone/ }));
    await user.click(screen.getByRole("button", { name: "Save Workout" }));

    expect(
      await screen.findByRole("heading", { name: "My Workouts" }),
    ).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/workouts");
    expect(await screen.findByText("Workout saved.")).toBeInTheDocument();
    expect(sent.body).toMatchObject({
      activity_type: "run",
      start_local: "2026-07-04T07:30",
      time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      duration: 3723,
      elevation_gain: 100,
      average_heart_rate: null,
      title: "Track day",
      location: "Boulder, CO",
      visibility: "everyone",
      allow_comments: true,
      indoor: false,
    });
    expect(sent.body?.distance).toBeCloseTo(4988.97, 1);
  });

  it("refuses a Workout without a duration before sending it", async () => {
    serveSignedInSession();
    const sent = captureCreate();
    const { user } = await openForm();

    await user.click(screen.getByRole("radio", { name: "Run" }));
    setStart("2026-07-04T07:30");
    await user.click(screen.getByRole("button", { name: "Save Workout" }));

    expect(
      await screen.findByText("Enter how long the Workout lasted."),
    ).toBeInTheDocument();
    expect(sent.body).toBeUndefined();
  });

  it("shows the server's reason when it refuses a field", async () => {
    serveSignedInSession();
    server.use(
      http.post("/api/workouts/", () =>
        HttpResponse.json(
          { start_local: ["A Workout cannot start in the future."] },
          { status: 400 },
        ),
      ),
    );
    const { user } = await openForm();

    await user.click(screen.getByRole("radio", { name: "Swim" }));
    setStart("2026-07-04T07:30");
    await user.type(screen.getByLabelText("Minutes"), "30");
    await user.click(screen.getByRole("button", { name: "Save Workout" }));

    expect(
      await screen.findByText("A Workout cannot start in the future."),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Date and time")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
  });
});
