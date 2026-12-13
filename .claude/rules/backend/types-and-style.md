---
description: Type usage and coding style conventions for maintainability
paths:
  - "backend/**/*.py"
---

# Types and Style

- Annotate every function and method signature, parameters and return type
- Code must pass `poetry run mypy .` (with django-stubs and djangorestframework-stubs) and `poetry run ruff check .`; do not silence either with `# type: ignore` or `# noqa` without a comment saying why
- Create dataclasses for any complex or non obvious data structures that aren't used in a serializer
