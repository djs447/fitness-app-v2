import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { server } from "@/test/server";

import { withCsrfToken } from "./client";

const UNSAFE_METHODS = ["POST", "PUT", "PATCH", "DELETE"];

describe("CSRF header on API requests", () => {
  it.each(UNSAFE_METHODS)(
    "sends the CSRF cookie as X-CSRFToken on %s",
    async (method) => {
      document.cookie = "csrftoken=token-from-cookie; path=/";

      const request = await withCsrfToken(
        new Request(`${location.origin}/api/x/`, { method }),
      );

      expect(request.headers.get("X-CSRFToken")).toBe("token-from-cookie");
    },
  );

  it("does not send X-CSRFToken on GET", async () => {
    document.cookie = "csrftoken=token-from-cookie; path=/";

    const request = await withCsrfToken(
      new Request(`${location.origin}/api/x/`),
    );

    expect(request.headers.has("X-CSRFToken")).toBe(false);
  });

  it("fetches the CSRF cookie first when the browser has none", async () => {
    server.use(
      http.get("/api/accounts/csrf/", () => {
        // Stands in for Django's Set-Cookie header, which jsdom does not apply.
        document.cookie = "csrftoken=fresh-token; path=/";
        return new HttpResponse(null, { status: 204 });
      }),
    );

    const request = await withCsrfToken(
      new Request(`${location.origin}/api/x/`, { method: "POST" }),
    );

    expect(request.headers.get("X-CSRFToken")).toBe("fresh-token");
  });
});
