import createClient, { type Middleware } from "openapi-fetch";

import type { paths } from "./schema";

/**
 * The one HTTP client for the Django API, typed from the generated schema.
 *
 * Auth is Django's session cookie on one origin (ADR-0001): the browser sends
 * cookies itself, and the SPA keeps no tokens. Unsafe methods carry the CSRF
 * token from Django's cookie in the X-CSRFToken header.
 */
export const api = createClient<paths>({
  baseUrl: location.origin,
  credentials: "same-origin",
  // Look fetch up per request, not once at import, so a patched fetch (MSW in
  // tests, or a monitoring wrapper) is always used.
  fetch: async (request) => globalThis.fetch(request),
});

const csrfMiddleware: Middleware = {
  async onRequest({ request }) {
    return withCsrfToken(request);
  },
};

api.use(csrfMiddleware);

/** Adds the X-CSRFToken header to unsafe requests, fetching the cookie first if needed. */
export async function withCsrfToken(request: Request): Promise<Request> {
  if (SAFE_METHODS.has(request.method)) return request;

  const token = readCookie(CSRF_COOKIE_NAME) ?? (await fetchCsrfToken());
  if (token) request.headers.set(CSRF_HEADER_NAME, token);
  return request;
}

async function fetchCsrfToken(): Promise<string | undefined> {
  // GET is a safe method, so this request does not recurse into the middleware's
  // token lookup.
  await api.GET("/api/accounts/csrf/");
  return readCookie(CSRF_COOKIE_NAME);
}

function readCookie(name: string): string | undefined {
  const prefix = `${name}=`;
  const cookie = document.cookie
    .split(";")
    .map((part) => part.trim())
    .find((part) => part.startsWith(prefix));
  return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : undefined;
}

const CSRF_COOKIE_NAME = "csrftoken";
const CSRF_HEADER_NAME = "X-CSRFToken";
const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS", "TRACE"]);
