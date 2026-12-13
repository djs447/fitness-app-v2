---
description: Global and async state guidance (TanStack Query, Context, URL state)
paths:
  - "frontend/**"
---

## State management

- **Server data:** all of it goes through **TanStack Query**. Keep it in the query cache; never copy it into component state or Context.
- **The signed-in User** comes from a query (e.g. the current-user endpoint), not from a Context copy.
- **Client-only UI state:** local state first; React **Context** and **`useReducer`** when they simplify the tree.
- **Heavy global client state:** consider **Zustand** or **Redux Toolkit** only when complexity justifies it.
- **URL-driven state:** use router search params when the view should be linkable or restorable.
