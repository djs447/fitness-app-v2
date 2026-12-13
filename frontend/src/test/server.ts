import { setupServer } from "msw/node";

/** Mock API server shared by all tests. Tests add handlers with `server.use(...)`. */
export const server = setupServer();
