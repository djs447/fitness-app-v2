import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import type { components } from "@/api/schema";
import { serveSignedInSession } from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

type FollowRequest = components["schemas"]["FollowRequest"];

function request(id: number, username: string, displayName = "") {
  return {
    id,
    follower: { id: id + 1000, username, display_name: displayName },
    created_at: "2026-12-01T10:00:00Z",
  } satisfies FollowRequest;
}

/** Serves pending requests, dropping each one once it is answered. */
function serveFollowRequests(pending: FollowRequest[], total = pending.length) {
  let waiting = [...pending];
  let count = total;
  const answered: string[] = [];
  const answer = (action: string) =>
    http.post<{ id: string }>(
      `/api/social/follow-requests/:id/${action}/`,
      ({ params }) => {
        answered.push(`${action} ${params.id}`);
        waiting = waiting.filter((item) => String(item.id) !== params.id);
        count -= 1;
        return new HttpResponse(null, { status: 204 });
      },
    );
  server.use(
    http.get("/api/social/follow-requests/", () =>
      HttpResponse.json({ count, results: waiting }),
    ),
    answer("accept"),
    answer("decline"),
  );
  return answered;
}

describe("Followers menu", () => {
  it("stays hidden while no Follow Request is pending", async () => {
    serveSignedInSession();

    renderRoutes(routes, "/");

    await screen.findByRole("heading", { name: "Feed" });
    expect(
      screen.queryByRole("button", { name: /Followers/ }),
    ).not.toBeInTheDocument();
  });

  it("lists pending requests by name", async () => {
    // FR-SOC-003
    serveSignedInSession();
    serveFollowRequests([request(1, "kim", "Kim Lee"), request(2, "jo")]);
    const user = userEvent.setup();

    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", {
        name: "Followers: 2 pending Follow Requests",
      }),
    );
    expect(await screen.findByText("Kim Lee")).toBeInTheDocument();
    expect(screen.getByText("jo")).toBeInTheDocument();
  });

  it("says how many more wait beyond those listed", async () => {
    serveSignedInSession();
    serveFollowRequests([request(1, "kim")], 23);
    const user = userEvent.setup();

    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", {
        name: "Followers: 23 pending Follow Requests",
      }),
    );
    expect(await screen.findByText("and 22 more")).toBeInTheDocument();
  });

  it("accepts a request, and disappears once none remain", async () => {
    // FR-SOC-003
    serveSignedInSession();
    const answered = serveFollowRequests([request(1, "kim")]);
    const user = userEvent.setup();

    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", {
        name: "Followers: 1 pending Follow Request",
      }),
    );
    await user.click(
      await screen.findByRole("menuitem", { name: "Accept kim" }),
    );

    await waitFor(() => {
      expect(
        screen.queryByRole("button", { name: /Followers/ }),
      ).not.toBeInTheDocument();
    });
    expect(answered).toEqual(["accept 1"]);
  });

  it("declines one request and keeps listing the rest", async () => {
    // FR-SOC-003
    serveSignedInSession();
    const answered = serveFollowRequests([request(1, "kim"), request(2, "jo")]);
    const user = userEvent.setup();

    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", {
        name: "Followers: 2 pending Follow Requests",
      }),
    );
    await user.click(
      await screen.findByRole("menuitem", { name: "Decline kim" }),
    );

    // The menu stays open, so the next request can be answered at once.
    await waitFor(() => {
      expect(
        screen.queryByRole("menuitem", { name: "Decline kim" }),
      ).not.toBeInTheDocument();
    });
    expect(
      screen.getByRole("menuitem", { name: "Accept jo" }),
    ).toBeInTheDocument();
    expect(answered).toEqual(["decline 1"]);
  });
});
