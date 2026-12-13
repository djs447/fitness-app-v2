import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { routes } from "@/app/routes";
import { renderRoutes } from "@/test/render";
import { server } from "@/test/server";

const RUNNER = { id: 1, username: "runner" };

/** A session that starts signed out and answers sign-in with `signInReply`. */
function mockSession(
  signInReply: () => Response = () => HttpResponse.json(RUNNER),
) {
  let signedIn = false;
  const attempts: unknown[] = [];
  server.use(
    http.get("/api/accounts/me/", () =>
      signedIn
        ? HttpResponse.json(RUNNER)
        : HttpResponse.json({ detail: "Not signed in." }, { status: 403 }),
    ),
    http.get(
      "/api/accounts/csrf/",
      () => new HttpResponse(null, { status: 204 }),
    ),
    http.post("/api/accounts/sign-in/", async ({ request }) => {
      attempts.push(await request.json());
      const reply = signInReply();
      signedIn = reply.ok;
      return reply;
    }),
  );
  return { attempts };
}

function refusal(code: string, status: number, extra: object = {}) {
  return () =>
    HttpResponse.json({ code, detail: "Refused.", ...extra }, { status });
}

async function fillAndSubmit(identifier = "runner", password = "secret-pass") {
  const user = userEvent.setup();
  await user.type(
    await screen.findByLabelText("Username or Email"),
    identifier,
  );
  await user.type(screen.getByLabelText("Password"), password);
  await user.click(screen.getByRole("button", { name: "Sign in" }));
  return user;
}

describe("Sign-in card", () => {
  it("offers sign-in, Register, and a Forgot My Password marked as coming soon", async () => {
    mockSession();

    renderRoutes(routes, "/sign-in");

    expect(
      await screen.findByRole("heading", { name: "Sign in" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Username or Email")).toHaveAttribute(
      "autocomplete",
      "username",
    );
    expect(screen.getByLabelText("Password")).toHaveAttribute(
      "type",
      "password",
    );
    expect(screen.getByRole("link", { name: "Register" })).toHaveAttribute(
      "href",
      "/register",
    );
    const forgot = screen.getByRole("link", { name: /Forgot My Password/ });
    expect(forgot).toHaveAttribute("aria-disabled", "true");
    expect(forgot).toHaveTextContent("(coming soon)");
    expect(forgot).not.toHaveAttribute("href");
  });

  it("shows and hides the password", async () => {
    mockSession();
    const user = userEvent.setup();
    renderRoutes(routes, "/sign-in");

    const toggle = await screen.findByRole("button", { name: "Show password" });
    await user.click(toggle);

    expect(screen.getByLabelText("Password")).toHaveAttribute("type", "text");
    expect(toggle).toHaveAttribute("aria-pressed", "true");
  });

  it("opens the Register page", async () => {
    mockSession();
    const user = userEvent.setup();
    renderRoutes(routes, "/sign-in");

    await user.click(await screen.findByRole("link", { name: "Register" }));

    expect(
      await screen.findByRole("heading", { name: "Create an account" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to sign in" }),
    ).toBeInTheDocument();
  });
});

describe("Signing in", () => {
  it("sends the identifier and password, then lands on the Feed", async () => {
    // FR-AUTH-003
    const { attempts } = mockSession();
    renderRoutes(routes, "/sign-in");

    await fillAndSubmit("runner@example.com", "secret-pass");

    expect(
      await screen.findByRole("heading", { name: "Feed" }),
    ).toBeInTheDocument();
    expect(attempts).toEqual([
      { identifier: "runner@example.com", password: "secret-pass" },
    ]);
  });

  it("returns to the page the visitor first asked for", async () => {
    // FR-AUTH-009
    mockSession();
    const { router } = renderRoutes(routes, "/?week=2026-12-07");

    await screen.findByRole("heading", { name: "Sign in" });
    await fillAndSubmit();

    await screen.findByRole("heading", { name: "Feed" });
    expect(router.state.location.search).toBe("?week=2026-12-07");
  });

  it("sends a User who is already signed in to the Feed", async () => {
    server.use(http.get("/api/accounts/me/", () => HttpResponse.json(RUNNER)));

    renderRoutes(routes, "/sign-in");

    expect(
      await screen.findByRole("heading", { name: "Feed" }),
    ).toBeInTheDocument();
  });
});

describe("Sign-in errors", () => {
  it("says the credentials are wrong and marks both fields", async () => {
    mockSession(refusal("invalid_credentials", 400));
    renderRoutes(routes, "/sign-in");

    await fillAndSubmit();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "That Username, Email or password is incorrect.",
    );
    expect(screen.getByLabelText("Username or Email")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
    expect(screen.getByLabelText("Password")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
  });

  it("asks a User to verify their Email first", async () => {
    // FR-AUTH-004
    mockSession(refusal("email_not_verified", 403));
    renderRoutes(routes, "/sign-in");

    await fillAndSubmit();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Verify your Email before signing in.",
    );
  });

  it("says how long to wait after too many failed attempts", async () => {
    // NFR-SEC-003
    mockSession(refusal("rate_limited", 429, { retry_after: 541 }));
    renderRoutes(routes, "/sign-in");

    await fillAndSubmit();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Too many failed attempts. Try again in 10 minutes.",
    );
  });

  it("explains an unexpected failure without blaming the credentials", async () => {
    mockSession(() => HttpResponse.json({}, { status: 500 }));
    renderRoutes(routes, "/sign-in");

    await fillAndSubmit();

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(
        "Sign-in failed. Try again in a moment.",
      );
    });
    expect(screen.getByLabelText("Password")).not.toHaveAttribute(
      "aria-invalid",
      "true",
    );
  });
});
