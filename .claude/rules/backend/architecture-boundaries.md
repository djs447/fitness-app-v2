---
description: Enforce view, serializer, manager, task and module boundaries
paths:
  - "backend/**/*.py"
---

# Architecture Boundaries

- Business logic should exist in manager classes
- **`managers/` modules should contain classes only** (e.g. import/sync coordinator classes). **Do not** place module-level helper functions there; put pure helpers under `utils/` (or another non-manager module) instead.
- View/ViewSet classes should only exist as orchestrators
- Reading, serializing, and model creation from API calls should live in serializers
- **Prefer a single `serializers.py` per Django app** (at the app root or under `api/`) until multiple distinct API surfaces or large, unrelated serializer groups make splitting files clearly worthwhile. **Do not** add extra serializer modules (e.g. `sync_serializers.py`) preemptively.
- Imports should ALWAYS be top level, unless to get around a circle dependency error

## Celery tasks

- Tasks take primary keys, never model instances, and load what they need themselves
- Tasks must be idempotent: running the same task twice for the same primary key leaves the same result
- Enqueue tasks with `transaction.on_commit` so they never run against uncommitted rows
- Keep tasks thin: validate, then call manager classes for the work, in line with single responsibility
- Only the four kinds of background work listed in CLAUDE.md run in Celery; everything else, Notifications included, happens inside the request

## Sample Django app layout

Use this layout for each Django app (replace `myapp` with the app name):

```text
myapp/
├── __init__.py
├── admin.py
├── apps.py
├── constants.py
├── models.py
├── serializers.py        # optional; single module preferred until split is justified
├── tasks.py              # optional; include when the app has async/background work
├── api/
│   ├── __init__.py
│   ├── serializers.py    # optional when not using root-level serializers.py
│   ├── views.py
│   └── urls.py
├── managers/
│   └── __init__.py       # expose custom managers; add manager modules alongside as needed
├── utils/
│   └── __init__.py       # optional; module-level helpers (not manager classes)
└── migrations/
```