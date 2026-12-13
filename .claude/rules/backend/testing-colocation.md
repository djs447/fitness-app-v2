---
description: Keep unit tests co-located with the source/module they verify
paths:
  - "backend/tests/**/*.py"
---

# Test Co-location

- Place unit tests inside of the root tests folder. i.e. tests/transactions/test_apis.py, tests/transactions/test_managers.py
- If updating any common code or code that does not live in an app (i.e. global utils), place in the corresponding global folder in the tests directory