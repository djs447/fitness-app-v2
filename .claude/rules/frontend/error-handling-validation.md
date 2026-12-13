---
description: Validation with Zod, errors, logging, and boundaries
paths:
  - "frontend/**"
---

## Error handling and validation

- Use **Zod** to validate **forms** before submitting, e.g. Comment length 1 to 500 characters (FR-INT-003) and the required Manual Entry fields (FR-WKT-010). The server validates again and is authoritative.
- API response shapes come from the generated `src/api/schema.d.ts`; do not re-describe them in Zod.
- Show the server's validation messages to the user, e.g. why a .FIT upload was rejected (FR-WKT-006).
- Plan for production **error logging** (e.g. Sentry or equivalent).
- Style:
  - Handle errors **early**; prefer **early returns** over deep nesting.
  - Avoid redundant **`else`** after **`return`**.
  - Use **error boundaries** where unexpected UI failures should be contained.
