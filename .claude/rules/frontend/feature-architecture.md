---
description: Feature-based layout, hooks, validation, and thin pages (frontend/src/features)
paths:
  - "frontend/src/**/*.{ts,tsx}"
---

## Feature-based architecture

- Organize by **feature**, not by file type alone. Each feature is self-contained under `src/features/<feature>/`: `components/`, `hooks/`, `validation/`, `pages/`.
- Shared UI primitives live in `src/components/ui` (shadcn/ui). Other cross-feature code belongs under `src/shared/`. Avoid "god" `components/` or `utils/` buckets for unrelated code.
- **API:** the shared HTTP client lives in `src/api/`. Request and response types come from the generated `src/api/schema.d.ts`, which is never edited by hand; do not write API types by hand. Regenerate with `npm run api:types`.

### Custom hooks

- Server data hooks live in `src/features/<feature>/hooks/` and wrap TanStack Query's `useQuery`, `useInfiniteQuery` and `useMutation`. Pending and error state come from those hooks; do not duplicate them in `useState`.
- **Multi-field form state** belongs in feature hooks (e.g. `useManualEntryForm`), not many loose `useState` calls in pages.
- **Zod schemas** live in `src/features/<feature>/validation/`, not inside page files.
- Pages **compose UI**, handle **navigation**, and **trigger** actions; delegate API calls and error mapping to hooks.
- Prefer **`await`** in hooks; avoid `.then()` chains (see `code-quality-standards.md`).

### Component architecture

- **Pages** only compose reusable pieces. Feature-only layout goes in `src/features/<feature>/components/`.
- Do not copy the same structural UI across pages; extract a component or hook.

### Reference tree

```text
frontend/src/
  api/            # HTTP client + generated schema.d.ts
  components/ui/  # shadcn/ui primitives
  features/<feature>/
    components/
    hooks/
    validation/
    pages/
  shared/
```
