---
description: Require test-first development for every new or changed behavior
paths:
  - "backend/**/*.py"
---

# Test-first

- Start every change with a failing test for the requirement. Run it, watch it fail, then write the code that makes it pass
- For bug fixes, the failing test reproduces the bug before the fix
- Add integration tests in addition to unit tests when cross-module behavior is touched
- Tests of access rules cover the owner, an accepted Follower, a non-Follower, a blocked User in each direction, and Processing and Failed Workouts
