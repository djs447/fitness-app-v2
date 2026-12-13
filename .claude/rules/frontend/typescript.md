---
description: TypeScript usage and strictness for this project
paths:
  - "frontend/**"
---

## TypeScript

- Use TypeScript for all application code.
- Prefer **interfaces** over `type` aliases where both fit.
- Avoid **enums**; prefer const maps or string unions.
- Use **functional components** with explicit prop interfaces.
- Keep **`strict`** mode enabled in `tsconfig` for type safety.