import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import type { components } from "@/api/schema";
import { serveSignedInSession } from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

type Notification = components["schemas"]["Notification"];

function notification(
  id: number,
  overrides: Partial<Notification> = {},
): Notification {
  return {
    id,
    kind: "like",
    actor: { id: id + 100, username: "kim", display_name: "Kim Lee" },
    workout: { id: 5, title: "Morning Run" },
    created_at: "2026-12-20T09:00:00Z",
    is_read: false,
    ...overrides,
  };
}

/** Serves the bell's count and list, recording each mark-read request. */
function serveNotifications(items: Notification[]) {
  let unread = items.filter((item) => !item.is_read).length;
  const markedUpTo: unknown[] = [];
  server.use(
    http.get("/api/interactions/notifications/unread-count/", () =>
      HttpResponse.json({ unread_count: unread }),
    ),
    http.get("/api/interactions/notifications/", () =>
      HttpResponse.json({ next: null, previous: null, results: items }),
    ),
    http.post(
      "/api/interactions/notifications/mark-read/",
      async ({ request }) => {
        markedUpTo.push(await request.json());
        unread = 0;
        return new HttpResponse(null, { status: 204 });
      },
    ),
  );
  return markedUpTo;
}

describe("Notifications bell", () => {
  it("shows no count while nothing is unread", async () => {
    serveSignedInSession();
    serveNotifications([notification(1, { is_read: true })]);

    renderRoutes(routes, "/");

    expect(
      await screen.findByRole("button", { name: "Notifications" }),
    ).toBeInTheDocument();
  });

  it("counts the unread Notifications", async () => {
    // FR-INT-008
    serveSignedInSession();
    serveNotifications([notification(2), notification(1)]);

    renderRoutes(routes, "/");

    expect(
      await screen.findByRole("button", { name: "Notifications: 2 unread" }),
    ).toBeInTheDocument();
  });

  it("lists each Notification, linking to what it concerns", async () => {
    // FR-INT-007, FR-INT-008
    serveSignedInSession();
    serveNotifications([
      notification(4),
      notification(3, {
        kind: "comment",
        actor: { id: 9, username: "jo", display_name: "" },
      }),
      notification(2, {
        kind: "follow",
        actor: { id: 9, username: "jo", display_name: "" },
        workout: null,
      }),
      notification(1, {
        kind: "follow_request",
        actor: { id: 8, username: "al", display_name: "" },
        workout: null,
      }),
    ]);
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", { name: /^Notifications/ }),
    );

    const menu = await screen.findByRole("menu");
    expect(
      await within(menu).findByRole("menuitem", {
        name: /Kim Lee Liked Morning Run/,
      }),
    ).toHaveAttribute("href", "/workouts/5");
    expect(
      within(menu).getByRole("menuitem", {
        name: /jo Commented on Morning Run/,
      }),
    ).toHaveAttribute("href", "/workouts/5");
    expect(
      within(menu).getByRole("menuitem", { name: /jo followed you/ }),
    ).toHaveAttribute("href", "/people?q=jo");
    expect(
      within(menu).getByRole("menuitem", { name: /al asked to follow you/ }),
    ).toHaveAttribute("href", "/people?q=al");
  });

  it("marks read what it showed once opened", async () => {
    // FR-INT-008
    serveSignedInSession();
    const markedUpTo = serveNotifications([notification(7), notification(6)]);
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", { name: "Notifications: 2 unread" }),
    );
    expect(
      await screen.findAllByRole("menuitem", { name: /Kim Lee Liked/ }),
    ).toHaveLength(2);
    await user.keyboard("{Escape}");

    expect(
      await screen.findByRole("button", { name: "Notifications" }),
    ).toBeInTheDocument();
    expect(markedUpTo).toEqual([{ up_to: 7 }]);
  });

  it("does not mark anything read when all were already seen", async () => {
    serveSignedInSession();
    const markedUpTo = serveNotifications([notification(1, { is_read: true })]);
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", { name: "Notifications" }),
    );
    await screen.findByRole("menuitem", { name: /Kim Lee Liked/ });

    await waitFor(() => {
      expect(markedUpTo).toEqual([]);
    });
  });

  it("says when there are no Notifications yet", async () => {
    serveSignedInSession();
    serveNotifications([]);
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", { name: "Notifications" }),
    );

    expect(
      await screen.findByText("No Notifications yet."),
    ).toBeInTheDocument();
  });
});
