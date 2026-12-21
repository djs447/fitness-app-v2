import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import { buildUserSummary, serveSignedInSession } from "@/test/fixtures";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

type Blocked = ReturnType<typeof buildUserSummary>;

/** Serves Settings and the Blocked list, recording each change sent. */
function serveSettings(approveFollowers: boolean, blocked: Blocked[] = []) {
  let current = approveFollowers;
  let stillBlocked = [...blocked];
  const sent: unknown[] = [];
  server.use(
    http.get("/api/accounts/settings/", () =>
      HttpResponse.json({ approve_followers: current }),
    ),
    http.patch("/api/accounts/settings/", async ({ request }) => {
      const body = (await request.json()) as { approve_followers: boolean };
      sent.push(body);
      current = body.approve_followers;
      return HttpResponse.json({ approve_followers: current });
    }),
    http.get("/api/social/blocks/", () => HttpResponse.json(stillBlocked)),
    http.delete<{ id: string }>(
      "/api/social/users/:id/block/",
      ({ params }) => {
        const unblocked = stillBlocked.find((u) => String(u.id) === params.id);
        stillBlocked = stillBlocked.filter((u) => u !== unblocked);
        return HttpResponse.json({
          ...unblocked,
          follow_state: "not_following",
        });
      },
    ),
  );
  return sent;
}

describe("Settings", () => {
  it("turns Approve Followers on", async () => {
    // FR-SOC-003
    serveSignedInSession();
    const sent = serveSettings(false);
    const user = userEvent.setup();
    renderRoutes(routes, "/settings");

    const toggle = await screen.findByRole("checkbox", {
      name: "Approve Followers",
    });
    expect(toggle).not.toBeChecked();
    await user.click(toggle);

    await waitFor(() => {
      expect(toggle).toBeChecked();
    });
    expect(sent).toEqual([{ approve_followers: true }]);
  });

  it("explains that turning it off accepts waiting requests", async () => {
    serveSignedInSession();
    serveSettings(true);
    renderRoutes(routes, "/settings");

    expect(
      await screen.findByText(/Turning this off accepts every waiting request/),
    ).toBeInTheDocument();
  });

  it("lists blocked Users and unblocks one", async () => {
    // FR-SOC-013
    serveSignedInSession();
    serveSettings(false, [
      buildUserSummary({ username: "kim", follow_state: "blocked" }),
      buildUserSummary({ username: "jo", follow_state: "blocked" }),
    ]);
    const user = userEvent.setup();
    renderRoutes(routes, "/settings");

    await user.click(
      await screen.findByRole("button", { name: "Unblock kim" }),
    );

    await waitFor(() => {
      expect(screen.queryByText("kim")).not.toBeInTheDocument();
    });
    expect(screen.getByText("jo")).toBeInTheDocument();
  });

  it("says when nobody is blocked", async () => {
    serveSignedInSession();
    serveSettings(false);
    renderRoutes(routes, "/settings");

    expect(
      await screen.findByText("You have not blocked anyone."),
    ).toBeInTheDocument();
  });
});
