import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import type { components } from "@/api/schema";
import { buildUserSummary, serveSignedInSession } from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

type UserSummary = components["schemas"]["UserSummary"];

/** Serves search results, recording each search text asked for. */
function serveSearch(results: UserSummary[]) {
  const searches: string[] = [];
  server.use(
    http.get("/api/social/users/", ({ request }) => {
      searches.push(new URL(request.url).searchParams.get("q") ?? "");
      return HttpResponse.json({ next: null, previous: null, results });
    }),
  );
  return searches;
}

async function searchFor(text: string) {
  const user = userEvent.setup();
  await user.type(
    await screen.findByRole("searchbox", { name: "Search people" }),
    text,
  );
  await user.click(screen.getByRole("button", { name: "Search" }));
  return user;
}

describe("Find People", () => {
  it("searches by name and shows each User's Follow state", async () => {
    // FR-SOC-009, FR-SOC-010
    serveSignedInSession();
    const searches = serveSearch([
      buildUserSummary({ username: "kim", display_name: "Kim Lee" }),
      buildUserSummary({ username: "jo", follow_state: "following" }),
      buildUserSummary({ username: "al", follow_state: "requested" }),
    ]);
    renderRoutes(routes, "/people");

    await searchFor("trail");

    const kim = await screen.findByRole("listitem", { name: "Kim Lee" });
    expect(within(kim).getByText("@kim")).toBeInTheDocument();
    expect(
      within(kim).getByRole("button", { name: "Follow" }),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("listitem", { name: "jo" })).getByRole("button", {
        name: "Following",
      }),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("listitem", { name: "al" })).getByRole("button", {
        name: "Requested",
      }),
    ).toBeInTheDocument();
    expect(searches).toEqual(["trail"]);
  });

  it("does not search for fewer than two characters", async () => {
    serveSignedInSession();
    const searches = serveSearch([]);
    renderRoutes(routes, "/people");

    await searchFor("a");

    expect(
      await screen.findByText("Enter at least 2 characters."),
    ).toBeInTheDocument();
    expect(searches).toEqual([]);
  });

  it("says when nobody matches", async () => {
    serveSignedInSession();
    serveSearch([]);
    renderRoutes(routes, "/people");

    await searchFor("nobody");

    expect(
      await screen.findByText("No one matches “nobody”."),
    ).toBeInTheDocument();
  });

  it("follows a User from the results", async () => {
    // FR-SOC-001
    serveSignedInSession();
    const kim = buildUserSummary({ username: "kim" });
    serveSearch([kim]);
    server.use(
      http.post(`/api/social/users/${String(kim.id)}/follow/`, () =>
        HttpResponse.json({ ...kim, follow_state: "following" }),
      ),
    );
    renderRoutes(routes, "/people");

    const user = await searchFor("kim");
    await user.click(await screen.findByRole("button", { name: "Follow" }));

    expect(
      await screen.findByRole("button", { name: "Following" }),
    ).toBeInTheDocument();
  });

  it("unblocks a User the viewer has blocked", async () => {
    // FR-SOC-013
    serveSignedInSession();
    const kim = buildUserSummary({ username: "kim", follow_state: "blocked" });
    serveSearch([kim]);
    server.use(
      http.delete(`/api/social/users/${String(kim.id)}/block/`, () =>
        HttpResponse.json({ ...kim, follow_state: "not_following" }),
      ),
    );
    renderRoutes(routes, "/people");

    const user = await searchFor("kim");
    await user.click(await screen.findByRole("button", { name: "Unblock" }));

    expect(
      await screen.findByRole("button", { name: "Follow" }),
    ).toBeInTheDocument();
  });
});
