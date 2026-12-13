---
description: Enforce code performance with respect to queries, loops, and intensive operations
paths:
  - "backend/**/*.py"
---

# Code Performance
- Avoid DB calls inside of loops when possible
- Prefer creating a map or list and doing one query for get operations
- Prefer creating a list of model instances and doing one bulk create instead of calling Model.objects.create() inside of a loop
- When querying with the Django ORM, use select_related and prefetch_related if we are going to access the related properties later on in the code path
- Paginate the Feed and My Workouts with keyset (cursor) pagination on Workout start time plus id, never offset pagination, so paging never skips or repeats Workouts when new ones arrive (FR-FEED-004) and a page of 20 stays within 1 second (NFR-PERF-001)
