---
description: UI components, theming, accessibility and responsive layout
paths:
  - "frontend/src/**/*.{tsx,css}"
---

## UI and styling

- Build UI from **shadcn/ui** components in `src/components/ui`, styled with **Tailwind CSS**. Build interactive controls from the shadcn/Radix primitives rather than hand-rolled elements.
- Responsive layout uses Tailwind's responsive utilities, for phone and desktop screens (C-004, NFR-COMP-001).

### Theming

- Do not hardcode palette colors in components. Theme tokens are shadcn CSS variables, and they change only in the Tailwind/CSS theme file.
- Activity Type colors come from the Activity Type definition, never from per-sport branches in components.

### Accessibility

- Meet **WCAG 2.1 AA** (NFR-ACC-001).
- Color is never the only signal: every color-coded element also has text or an accessible label, e.g. each Calendar marker names its Activity Type (FR-CAL-007).
- Use semantic HTML and ARIA only where native semantics fall short; every control has an accessible name and is reachable by keyboard.
