---
description: Keep modules and funtions/classes aligned to single responsibility
paths:
  - "backend/**/*.py"
---

# Single Responsibility

- Each class, function, and module should have one clear responsibility
- Split code when a unit handles multiple unrelated reasons to change
- Keep endpoint/command/task layers focused on validation, mapping, and dispatch
- Keep business rules and business logic in managers
- Prefer composition of small focused units over large multi-purpose components