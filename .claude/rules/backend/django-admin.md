---
description: Register every model in the Django admin
paths:
  - "backend/**/admin.py"
---

# Django admin

- Create and register a `ModelAdmin` subclass for every new model. The Django admin is how site operators manage Users and content; there is no separate moderation interface (C-005)
- The admin must never link to or serve an original .FIT file through a public URL. Original files are reached only through the authenticated, owner-checked view (NFR-SEC-006)
