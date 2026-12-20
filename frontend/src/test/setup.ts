import "@testing-library/jest-dom/vitest";

import { cleanup, configure } from "@testing-library/react";
import { afterAll, afterEach, beforeAll } from "vitest";

import { server } from "./server";

// jsdom has no ResizeObserver; Radix radios and checkboxes measure themselves
// with it. Nothing in jsdom ever resizes, so a stub that never calls back is exact.
// The definition-of-done checks run side by side, so a page's first render can
// take over a second under load. A real failure still fails, only later.
configure({ asyncUtilTimeout: 5000 });

globalThis.ResizeObserver = class {
  observe() {
    // Never resizes.
  }
  unobserve() {
    // Never resizes.
  }
  disconnect() {
    // Never resizes.
  }
};

beforeAll(() => {
  server.listen({ onUnhandledFrame: "error" });
});

afterEach(() => {
  cleanup();
  server.resetHandlers();
  clearCookies();
});

afterAll(() => {
  server.close();
});

function clearCookies() {
  for (const cookie of document.cookie.split(";")) {
    const name = cookie.split("=")[0]?.trim();
    if (name)
      document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/`;
  }
}
