---
description: Showing units, times and text size to the viewer
paths:
  - "frontend/**"
---

## Units and time

- The API returns SI values (metres, seconds, metres per second). Convert them to the viewer's units only in shared frontend formatters, never in components one by one (C-006, FR-MET-007)
- Units follow the viewer's preferences: metric or imperial, and metres or yards for swimming. Which Metric shows as pace or speed, and in which unit, comes from the Activity Type definition
- Show every Workout time in the Workout's own IANA time zone, not the browser's (FR-MET-008, FR-WKT-021, FR-CAL-004)
- Format numbers, dates and times with the `Intl` APIs
- There is no multi-language or RTL requirement at launch; write UI copy in English using CONTEXT.md terms
- Layouts must survive text resized to 200% (WCAG 2.1 SC 1.4.4)
