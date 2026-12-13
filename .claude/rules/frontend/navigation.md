---
description: Routing with React Router
paths:
  - "frontend/src/**/*.{ts,tsx}"
---

## Navigation

- Use **React Router**. Define the route table in one place.
- Wrap every signed-in route in a guard that sends visitors to sign-in. Only sign-up, sign-in, email verification and password reset are public (FR-AUTH-009). The guard is a convenience; the API still refuses the request.
- Keep linkable view state in URL search params, e.g. My Workouts filters (Activity Type, date range) and the Calendar month.
