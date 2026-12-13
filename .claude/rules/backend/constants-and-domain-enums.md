---
description: Centralize domain strings as constants/enums
paths:
  - "backend/**/*.py"
---

# Constants and Enums

- Define reusable string constants inside the `constants.py` module of an app
- When you think or know a string name will be reused now or in the future, create a constant value for it
- Name enums and their members with the CONTEXT.md terms exactly, e.g. `ProcessingStatus.PROCESSING` / `READY` / `FAILED` and `Visibility.EVERYONE` / `FOLLOWERS` / `ONLY_ME`
- Do not define constants for individual Activity Types, and do not branch on them (`if activity_type == RUN`). An Activity Type's name, color, icon, Metrics, units and FIT sport mapping live in its Activity Type definition; code reads those attributes (FR-MET-002)
