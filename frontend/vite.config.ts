import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const DJANGO_DEV_SERVER = "http://localhost:8000";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: {
    port: 5173,
    // The browser sees one origin, so Django's session and CSRF cookies just
    // work (ADR-0001). The Host header is kept, so Django's CSRF origin check
    // compares like with like.
    proxy: {
      "/api": { target: DJANGO_DEV_SERVER },
      "/admin": { target: DJANGO_DEV_SERVER },
      "/static": { target: DJANGO_DEV_SERVER },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    css: false,
  },
});
