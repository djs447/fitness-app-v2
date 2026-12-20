import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

import { routes } from "../routes";

function visitorSession() {
  server.use(
    http.get("/api/accounts/me/", () =>
      HttpResponse.json({ detail: "Not signed in." }, { status: 403 }),
    ),
  );
}

function signedInSession() {
  let signedIn = true;
  server.use(
    http.get("/api/accounts/me/", () =>
      signedIn
        ? HttpResponse.json({ id: 1, username: "runner" })
        : HttpResponse.json({ detail: "Not signed in." }, { status: 403 }),
    ),
    http.get(
      "/api/accounts/csrf/",
      () => new HttpResponse(null, { status: 204 }),
    ),
    http.post("/api/accounts/sign-out/", () => {
      signedIn = false;
      return new HttpResponse(null, { status: 204 });
    }),
  );
  return { isSignedIn: () => signedIn };
}

describe("Site header", () => {
  it("shows a visitor only the app name, with no navigation", async () => {
    visitorSession();

    renderRoutes(routes, "/sign-in");

    const header = await screen.findByRole("banner");
    expect(within(header).getByText("FITNESS APP")).toBeInTheDocument();
    expect(
      screen.queryByRole("navigation", { name: "Main" }),
    ).not.toBeInTheDocument();
  });

  it("shows a signed-in User the navigation tabs, with the current one marked", async () => {
    // FR-FEED-001
    signedInSession();

    renderRoutes(routes, "/");

    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "Feed" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("offers the tabs from a menu button on small screens", async () => {
    signedInSession();
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    await user.click(await screen.findByRole("button", { name: "Open menu" }));

    const menu = await screen.findByRole("dialog", { name: "Menu" });
    expect(
      within(menu).getByRole("link", { name: "Feed" }),
    ).toBeInTheDocument();
  });

  it("signs the User out from the account menu", async () => {
    // FR-AUTH-006
    const session = signedInSession();
    const user = userEvent.setup();
    renderRoutes(routes, "/");

    await user.click(
      await screen.findByRole("button", { name: "Account: runner" }),
    );
    await user.click(await screen.findByRole("menuitem", { name: "Sign out" }));

    expect(
      await screen.findByRole("heading", { name: "Sign in" }),
    ).toBeInTheDocument();
    expect(session.isSignedIn()).toBe(false);
    expect(
      screen.queryByRole("navigation", { name: "Main" }),
    ).not.toBeInTheDocument();
  });
});

describe("Site footer", () => {
  it.each([
    ["a visitor", visitorSession, "/sign-in"],
    ["a signed-in User", signedInSession, "/"],
  ])(
    "shows %s the social icons as labelled images, not links",
    async (_who, session, path) => {
      session();

      renderRoutes(routes, path);

      const footer = await screen.findByRole("contentinfo");
      for (const network of ["Facebook", "X", "Instagram", "LinkedIn"]) {
        expect(
          within(footer).getByRole("img", { name: network }),
        ).toBeInTheDocument();
      }
      expect(within(footer).queryAllByRole("link")).toHaveLength(0);
    },
  );
});
