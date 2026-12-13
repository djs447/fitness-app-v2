---
description: Python style conventions (classmethod vs staticmethod, helpers)
paths:
  - "backend/**/*.py"
---

# Code quality standards

## Do not use `@staticmethod`

- **Avoid `@staticmethod` on methods.** It strips the usual instance/class binding and encourages a pattern that is easy to misuse (callers cannot override in subclasses cleanly; the method does not participate in normal OOP dispatch).
- **Use `@classmethod` instead** when the logic belongs to the type: helpers that are only meaningful in the context of that class, factory-style builders, private guards used only by that class, or anything you might reasonably want to reference as `cls` later—even if the body does not use `cls` today.
- **Use a module-level helper** (typically under the app’s `utils/`, or another non-`managers/` module per architecture rules) when the logic is **reusable across multiple classes** or is **pure/domain-neutral** and does not need a class namespace. Serializers may call such helpers instead of hiding lookups in `@staticmethod` private methods.

## Runtime configuration (e.g. django-constance)

- When a setting is **always defined** in `CONSTANCE_CONFIG` (or equivalent), read it with **direct attribute access** (e.g. `config.MY_FLAG`). Do **not** wrap reads in `getattr(config, "MY_FLAG", default)` unless there is a documented, exceptional environment where the key may be absent.

## Avoid redundant aliases for types / class names

- **Do not** introduce a **local** variable that only holds a class and is used once (e.g. `mgr = SomeManager` then `mgr.method(...)`). Call **`SomeManager.method(...)`** directly.
- **Exception:** a short **local** name is fine when it **meaningfully shortens** repeated references in the same block (several calls) or clarifies a **long generic** in annotations—not to wrap a single static call.
- **Import aliases** (`from mod import VeryLongClassName as ShorterName`) at **module level** are fine when the real name is long and the shorter name is used consistently in the file—prefer that over odd line breaks or `noqa` solely for length.