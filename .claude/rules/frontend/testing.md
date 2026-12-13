---
description: Testing expectations (Vitest, RTL)
paths:
  - "frontend/src/**/*.test.{ts,tsx}"
---

## Testing

- **Unit tests:** **Vitest** + **React Testing Library** for components and hooks. Run with `npm run test -- --run`.
- Test-first: write the failing test for the requirement, watch it fail, then make it pass.
- Query by role and accessible name, the way a user would, which also checks accessible labels.
- **Snapshot tests** only where they add real signal (stable presentational components); avoid brittle snapshots.
