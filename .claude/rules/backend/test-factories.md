---
description: Use Django faker-backed model factories in tests
paths:
  - "backend/tests/**/*.py"
---

# Test Factories

- Never create database model objects inline in any `tests/**/*.py` files
- Each model should have a corresponding factory class inside of `tests/factories.py`
- ONLY create one factory class per Django model, NEVER make custom/individualized factory classes
- Factory defaults must be faker-backed/randomized for good coverage
- Tests should use factories for both create inputs and persisted records