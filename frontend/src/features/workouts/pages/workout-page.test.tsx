import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import {
  buildComment,
  buildUserSummary,
  buildWorkout,
  serveSignedInSession,
} from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

function serveWorkout(
  workout: ReturnType<typeof buildWorkout>,
  comments: ReturnType<typeof buildComment>[] = [],
) {
  server.use(
    http.get(`/api/interactions/workouts/${String(workout.id)}/comments/`, () =>
      HttpResponse.json({ next: null, previous: null, results: comments }),
    ),
    http.get(`/api/workouts/${String(workout.id)}/`, () =>
      HttpResponse.json(workout),
    ),
    // No series unless a test serves them.
    http.get(`/api/workouts/${String(workout.id)}/metric-series/`, () =>
      HttpResponse.json({ detail: "Not found." }, { status: 404 }),
    ),
    http.get("/api/workouts/mine/", () =>
      HttpResponse.json({ next: null, results: [] }),
    ),
  );
}

describe("Workout page", () => {
  it("shows the Workout's summary", async () => {
    // FR-MET-003
    serveSignedInSession();
    const workout = buildWorkout({
      title: "Hill repeats",
      elevation_gain: 120,
      average_heart_rate: 162,
    });
    serveWorkout(workout);

    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    expect(
      await screen.findByRole("heading", { name: "Hill repeats" }),
    ).toBeInTheDocument();
    expect(screen.getByText("120 m")).toBeInTheDocument();
    expect(screen.getByText("162 bpm")).toBeInTheDocument();
  });

  it("lets the owner delete it after confirming", async () => {
    // FR-WKT-026
    serveSignedInSession();
    const workout = buildWorkout({ title: "Mistake" });
    serveWorkout(workout);
    let deleted = false;
    server.use(
      http.delete(`/api/workouts/${String(workout.id)}/`, () => {
        deleted = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await user.click(await screen.findByRole("button", { name: "Delete" }));
    expect(deleted).toBe(false);
    await user.click(
      await screen.findByRole("button", { name: "Delete Workout" }),
    );

    expect(
      await screen.findByRole("heading", { name: "My Workouts" }),
    ).toBeInTheDocument();
    expect(deleted).toBe(true);
    expect(router.state.location.pathname).toBe("/workouts");
  });

  it("hides edit and delete from anyone but the owner", async () => {
    serveSignedInSession();
    const workout = buildWorkout({
      title: "Someone else's",
      owner: { id: 2, username: "other", display_name: "" },
    });
    serveWorkout(workout);

    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await screen.findByRole("heading", { name: "Someone else's" });
    expect(
      screen.queryByRole("link", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });
});

describe("Editing a Manual Entry", () => {
  it("fills the form from the Workout and saves the changes", async () => {
    // FR-WKT-023, FR-WKT-024
    serveSignedInSession();
    const workout = buildWorkout({
      title: "Old title",
      distance: 5000,
      duration: 1500,
      start_local: "2026-07-04T07:30:00",
      time_zone: "America/Denver",
    });
    serveWorkout(workout);
    let sent: Record<string, unknown> | undefined;
    server.use(
      http.patch(
        `/api/workouts/${String(workout.id)}/`,
        async ({ request }) => {
          sent = (await request.json()) as Record<string, unknown>;
          return HttpResponse.json({ ...workout, title: "New title" });
        },
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, `/workouts/${String(workout.id)}/edit`);

    const title = await screen.findByLabelText("Title");
    expect(title).toHaveValue("Old title");
    expect(screen.getByLabelText("Distance")).toHaveValue(5);
    expect(screen.getByLabelText("Minutes")).toHaveValue(25);
    expect(screen.getByLabelText("Date and time")).toHaveValue(
      "2026-07-04T07:30",
    );
    await user.clear(title);
    await user.type(title, "New title");
    await user.click(screen.getByRole("button", { name: "Save Workout" }));

    expect(
      await screen.findByRole("heading", { name: "New title" }),
    ).toBeInTheDocument();
    // The Workout keeps its own zone, whatever the browser's is.
    expect(sent).toMatchObject({
      title: "New title",
      time_zone: "America/Denver",
      start_local: "2026-07-04T07:30",
      distance: 5000,
    });
  });
});

describe("Following a Workout's owner", () => {
  function serveOthersWorkout(followState: "not_following" | "following") {
    const owner = buildUserSummary({
      username: "kim",
      display_name: "Kim Lee",
      follow_state: followState,
    });
    const workout = buildWorkout({
      title: "Kim's run",
      owner: {
        id: owner.id,
        username: owner.username,
        display_name: "Kim Lee",
      },
    });
    serveWorkout(workout);
    server.use(
      http.get(`/api/social/users/${String(owner.id)}/`, () =>
        HttpResponse.json(owner),
      ),
    );
    return { owner, workout };
  }

  it("follows the owner from their Workout", async () => {
    // FR-SOC-001, FR-SOC-010
    serveSignedInSession();
    const { owner, workout } = serveOthersWorkout("not_following");
    server.use(
      http.post(`/api/social/users/${String(owner.id)}/follow/`, () =>
        HttpResponse.json({ ...owner, follow_state: "following" }),
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await user.click(await screen.findByRole("button", { name: "Follow" }));

    expect(
      await screen.findByRole("button", { name: "Following" }),
    ).toBeInTheDocument();
  });

  it("unfollows the owner", async () => {
    // FR-SOC-004
    serveSignedInSession();
    const { owner, workout } = serveOthersWorkout("following");
    server.use(
      http.delete(`/api/social/users/${String(owner.id)}/follow/`, () =>
        HttpResponse.json({ ...owner, follow_state: "not_following" }),
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await user.click(await screen.findByRole("button", { name: "Following" }));

    expect(
      await screen.findByRole("button", { name: "Follow" }),
    ).toBeInTheDocument();
  });

  it("blocks the owner after confirming, and returns to the Feed", async () => {
    // FR-SOC-011
    serveSignedInSession();
    const { owner, workout } = serveOthersWorkout("following");
    let blocked = false;
    server.use(
      http.post(`/api/social/users/${String(owner.id)}/block/`, () => {
        blocked = true;
        return HttpResponse.json({ ...owner, follow_state: "blocked" });
      }),
    );
    const user = userEvent.setup();
    const { router } = renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await user.click(
      await screen.findByRole("button", { name: "More actions for Kim Lee" }),
    );
    await user.click(await screen.findByRole("menuitem", { name: "Block" }));
    expect(blocked).toBe(false);
    await user.click(
      await screen.findByRole("button", { name: "Block Kim Lee" }),
    );

    expect(await screen.findByText("You blocked Kim Lee.")).toBeInTheDocument();
    expect(blocked).toBe(true);
    expect(router.state.location.pathname).toBe("/");
  });

  it("shows no Follow button on the viewer's own Workout", async () => {
    serveSignedInSession();
    const workout = buildWorkout({ title: "Mine" });
    serveWorkout(workout);
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await screen.findByRole("heading", { name: "Mine" });
    expect(
      screen.queryByRole("button", { name: "Follow" }),
    ).not.toBeInTheDocument();
  });
});

describe("Comments on the Workout page", () => {
  it("lists every Comment oldest first, with its author", async () => {
    // FR-INT-004
    serveSignedInSession();
    const workout = buildWorkout({ title: "Long run", comment_count: 2 });
    serveWorkout(workout, [
      buildComment({
        body: "First!",
        author: { id: 7, username: "kim", display_name: "Kim Lee" },
      }),
      buildComment({ body: "Second" }),
    ]);
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    const section = await screen.findByRole("region", { name: "2 Comments" });
    const items = await within(section).findAllByRole("listitem");
    expect(
      within(items[0] as HTMLElement).getByText("Kim Lee"),
    ).toBeInTheDocument();
    expect(
      within(items[0] as HTMLElement).getByText("First!"),
    ).toBeInTheDocument();
    expect(
      within(items[1] as HTMLElement).getByText("Second"),
    ).toBeInTheDocument();
  });

  it("deletes a Comment after confirming", async () => {
    // FR-INT-005
    serveSignedInSession();
    const workout = buildWorkout({ title: "Long run", comment_count: 1 });
    const comment = buildComment({ body: "Oops", can_delete: true });
    let comments = [comment];
    serveWorkout(workout);
    server.use(
      http.get(
        `/api/interactions/workouts/${String(workout.id)}/comments/`,
        () =>
          HttpResponse.json({ next: null, previous: null, results: comments }),
      ),
      http.delete(`/api/interactions/comments/${String(comment.id)}/`, () => {
        comments = [];
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await user.click(
      await screen.findByRole("button", { name: "Delete Comment" }),
    );
    await user.click(await screen.findByRole("button", { name: "Delete it" }));

    await waitFor(() => {
      expect(screen.queryByText("Oops")).not.toBeInTheDocument();
    });
    expect(
      screen.getByRole("region", { name: "0 Comments" }),
    ).toBeInTheDocument();
  });

  it("offers no Delete on a Comment the viewer may not delete", async () => {
    serveSignedInSession();
    const workout = buildWorkout({ title: "Long run", comment_count: 1 });
    serveWorkout(workout, [
      buildComment({ body: "Theirs", can_delete: false }),
    ]);
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    await screen.findByText("Theirs");
    expect(
      screen.queryByRole("button", { name: "Delete Comment" }),
    ).not.toBeInTheDocument();
  });
});

describe("A FIT Upload's Workout page", () => {
  it("lets the owner download the original file", async () => {
    // FR-WKT-007
    serveSignedInSession();
    const workout = buildWorkout({ title: "Uploaded", source: "fit_upload" });
    serveWorkout(workout);
    renderRoutes(routes, `/workouts/${String(workout.id)}`);

    expect(
      await screen.findByRole("link", { name: "Download .FIT file" }),
    ).toHaveAttribute("href", `/api/workouts/${String(workout.id)}/fit-file/`);
  });

  it("offers no download of a Manual Entry or anyone else's file", async () => {
    serveSignedInSession();
    const manual = buildWorkout({ title: "Typed in" });
    const theirs = buildWorkout({
      title: "Theirs",
      source: "fit_upload",
      owner: { id: 2, username: "other", display_name: "" },
    });
    serveWorkout(manual);
    serveWorkout(theirs);
    server.use(
      http.get("/api/social/users/2/", () =>
        HttpResponse.json(buildUserSummary({ id: 2, username: "other" })),
      ),
    );

    const first = renderRoutes(routes, `/workouts/${String(manual.id)}`);
    await screen.findByRole("heading", { name: "Typed in" });
    expect(
      screen.queryByRole("link", { name: "Download .FIT file" }),
    ).not.toBeInTheDocument();
    first.unmount();

    renderRoutes(routes, `/workouts/${String(theirs.id)}`);
    await screen.findByRole("heading", { name: "Theirs" });
    expect(
      screen.queryByRole("link", { name: "Download .FIT file" }),
    ).not.toBeInTheDocument();
  });

  it("edits only what is not recorded data", async () => {
    // FR-WKT-023, FR-WKT-024
    serveSignedInSession();
    const workout = buildWorkout({
      title: "Saturday Run",
      source: "fit_upload",
      visibility: "followers",
    });
    serveWorkout(workout);
    let sent: Record<string, unknown> | undefined;
    server.use(
      http.patch(
        `/api/workouts/${String(workout.id)}/`,
        async ({ request }) => {
          sent = (await request.json()) as Record<string, unknown>;
          return HttpResponse.json({ ...workout, title: "Tempo" });
        },
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, `/workouts/${String(workout.id)}/edit`);

    const title = await screen.findByLabelText("Title");
    expect(screen.queryByLabelText("Distance")).not.toBeInTheDocument();
    await user.clear(title);
    await user.type(title, "Tempo");
    await user.click(screen.getByRole("button", { name: "Save Workout" }));

    expect(
      await screen.findByRole("heading", { name: "Tempo" }),
    ).toBeInTheDocument();
    expect(sent).toEqual({
      title: "Tempo",
      description: workout.description,
      visibility: "followers",
      allow_comments: true,
      hide_route: false,
    });
  });
});
