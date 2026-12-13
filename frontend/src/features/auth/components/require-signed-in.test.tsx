import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

import { RequireSignedIn } from "./require-signed-in";

const routes = [
  {
    element: <RequireSignedIn />,
    children: [{ path: "/", element: <h1>Signed-in page</h1> }],
  },
  { path: "/sign-in", element: <h1>Sign in</h1> },
];

describe("Signed-in route guard", () => {
  it("sends a visitor who is not signed in to sign-in", async () => {
    // FR-AUTH-009
    server.use(
      http.get("/api/accounts/me/", () =>
        HttpResponse.json({ detail: "Not signed in." }, { status: 403 }),
      ),
    );

    renderRoutes(routes, "/");

    expect(
      await screen.findByRole("heading", { name: "Sign in" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Signed-in page" }),
    ).not.toBeInTheDocument();
  });

  it("shows the page to a signed-in User", async () => {
    server.use(
      http.get("/api/accounts/me/", () =>
        HttpResponse.json({ id: 1, username: "runner" }),
      ),
    );

    renderRoutes(routes, "/");

    expect(
      await screen.findByRole("heading", { name: "Signed-in page" }),
    ).toBeInTheDocument();
  });
});
