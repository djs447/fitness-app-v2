import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import type { components } from "@/api/schema";
import {
  buildComment,
  buildUserSummary,
  buildWorkout,
  currentUser,
  serveSignedInSession,
} from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

type Workout = components["schemas"]["Workout"];

function serveFeedWith(workout: Workout) {
  server.use(
    http.get("/api/workouts/feed/", () =>
      HttpResponse.json({ next: null, results: [workout] }),
    ),
  );
}

async function findCard(title: string) {
  return screen.findByRole("article", { name: title });
}

describe("Liking from a Workout Card", () => {
  it("likes a Workout and counts the new Like", async () => {
    // FR-INT-001
    serveSignedInSession();
    const workout = buildWorkout({ title: "Tempo", like_count: 2 });
    serveFeedWith(workout);
    let liked = false;
    server.use(
      http.put(`/api/interactions/workouts/${String(workout.id)}/like/`, () => {
        liked = true;
        return HttpResponse.json({ like_count: 3, viewer_has_liked: true });
      }),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    const card = await findCard("Tempo");
    const like = within(card).getByRole("button", { name: "Like" });
    expect(like).toHaveAttribute("aria-pressed", "false");
    await user.click(like);

    expect(like).toHaveAttribute("aria-pressed", "true");
    expect(
      await within(card).findByRole("button", { name: "3 Likes" }),
    ).toBeInTheDocument();
    expect(liked).toBe(true);
  });

  it("removes the viewer's Like", async () => {
    // FR-INT-001
    serveSignedInSession();
    const workout = buildWorkout({
      title: "Tempo",
      like_count: 1,
      viewer_has_liked: true,
    });
    serveFeedWith(workout);
    server.use(
      http.delete(
        `/api/interactions/workouts/${String(workout.id)}/like/`,
        () => HttpResponse.json({ like_count: 0, viewer_has_liked: false }),
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    const card = await findCard("Tempo");
    await user.click(within(card).getByRole("button", { name: "Like" }));

    await waitFor(() => {
      expect(
        within(card).getByRole("button", { name: "Like" }),
      ).toHaveAttribute("aria-pressed", "false");
    });
    expect(within(card).getByText("0 Likes")).toBeInTheDocument();
  });

  it("opens who Liked it, each with a Follow button", async () => {
    // FR-INT-002
    serveSignedInSession();
    const workout = buildWorkout({ title: "Tempo", like_count: 2 });
    serveFeedWith(workout);
    server.use(
      http.get(`/api/interactions/workouts/${String(workout.id)}/likes/`, () =>
        HttpResponse.json({
          next: null,
          previous: null,
          results: [
            buildUserSummary({ username: "kim", display_name: "Kim Lee" }),
            buildUserSummary({
              id: currentUser.id,
              username: currentUser.username,
              display_name: currentUser.display_name,
            }),
          ],
        }),
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    const card = await findCard("Tempo");
    await user.click(within(card).getByRole("button", { name: "2 Likes" }));

    const dialog = await screen.findByRole("dialog", { name: "Liked by" });
    const kim = await within(dialog).findByRole("listitem", {
      name: "Kim Lee",
    });
    expect(
      within(kim).getByRole("button", { name: "Follow" }),
    ).toBeInTheDocument();
    // The viewer gets no button to follow themself.
    const me = within(dialog).getByRole("listitem", {
      name: currentUser.display_name,
    });
    expect(within(me).queryByRole("button")).not.toBeInTheDocument();
  });
});

describe("Commenting from a Workout Card", () => {
  it("opens the latest Comments and a link to all of them", async () => {
    // FR-FEED-005
    serveSignedInSession();
    const workout = buildWorkout({ title: "Tempo", comment_count: 5 });
    serveFeedWith(workout);
    server.use(
      http.get(
        `/api/interactions/workouts/${String(workout.id)}/comments/latest/`,
        () =>
          HttpResponse.json([
            buildComment({ body: "Third" }),
            buildComment({ body: "Fourth" }),
            buildComment({ body: "Fifth" }),
          ]),
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    const card = await findCard("Tempo");
    expect(within(card).getByText("5 Comments")).toBeInTheDocument();
    const toggle = within(card).getByRole("button", { name: "Comment" });
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    await user.click(toggle);

    expect(toggle).toHaveAttribute("aria-expanded", "true");
    const comments = await within(card).findAllByRole("listitem");
    expect(
      comments.map(
        (item) => within(item).getByText(/Third|Fourth|Fifth/).textContent,
      ),
    ).toEqual(["Third", "Fourth", "Fifth"]);
    expect(
      within(card).getByRole("link", { name: "View all 5 Comments" }),
    ).toHaveAttribute("href", `/workouts/${String(workout.id)}`);
  });

  it("adds a Comment and counts it", async () => {
    // FR-INT-003
    serveSignedInSession();
    const workout = buildWorkout({ title: "Tempo", comment_count: 0 });
    serveFeedWith(workout);
    let latest: ReturnType<typeof buildComment>[] = [];
    let sent: unknown;
    server.use(
      http.get(
        `/api/interactions/workouts/${String(workout.id)}/comments/latest/`,
        () => HttpResponse.json(latest),
      ),
      http.post(
        `/api/interactions/workouts/${String(workout.id)}/comments/`,
        async ({ request }) => {
          sent = await request.json();
          const comment = buildComment({ body: "Nice one" });
          latest = [comment];
          return HttpResponse.json(comment, { status: 201 });
        },
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    const card = await findCard("Tempo");
    await user.click(within(card).getByRole("button", { name: "Comment" }));
    await user.type(
      await within(card).findByLabelText("Add a Comment"),
      "Nice one",
    );
    await user.click(within(card).getByRole("button", { name: "Post" }));

    expect(await within(card).findByText("Nice one")).toBeInTheDocument();
    expect(within(card).getByText("1 Comment")).toBeInTheDocument();
    expect(within(card).getByLabelText("Add a Comment")).toHaveValue("");
    expect(sent).toEqual({ body: "Nice one" });
  });

  it("refuses an empty Comment before sending it", async () => {
    // FR-INT-003
    serveSignedInSession();
    const workout = buildWorkout({ title: "Tempo" });
    serveFeedWith(workout);
    let posted = false;
    server.use(
      http.get(
        `/api/interactions/workouts/${String(workout.id)}/comments/latest/`,
        () => HttpResponse.json([]),
      ),
      http.post(
        `/api/interactions/workouts/${String(workout.id)}/comments/`,
        () => {
          posted = true;
          return HttpResponse.json({}, { status: 201 });
        },
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    const card = await findCard("Tempo");
    await user.click(within(card).getByRole("button", { name: "Comment" }));
    await user.click(await within(card).findByRole("button", { name: "Post" }));

    expect(
      await within(card).findByText("Write something to Comment."),
    ).toBeInTheDocument();
    expect(posted).toBe(false);
  });

  it("hides the Comment box when comments are turned off", async () => {
    // FR-INT-006
    serveSignedInSession();
    const workout = buildWorkout({
      title: "Tempo",
      allow_comments: false,
      comment_count: 1,
    });
    serveFeedWith(workout);
    server.use(
      http.get(
        `/api/interactions/workouts/${String(workout.id)}/comments/latest/`,
        () => HttpResponse.json([buildComment({ body: "Kept" })]),
      ),
    );
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    const card = await findCard("Tempo");
    await user.click(within(card).getByRole("button", { name: "Comment" }));

    expect(await within(card).findByText("Kept")).toBeInTheDocument();
    expect(
      within(card).getByText("Comments are turned off for this Workout."),
    ).toBeInTheDocument();
    expect(
      within(card).queryByLabelText("Add a Comment"),
    ).not.toBeInTheDocument();
  });
});
