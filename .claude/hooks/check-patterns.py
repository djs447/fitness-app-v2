#!/usr/bin/env python3
"""PostToolUse hook: check the edited file for project rules no linter covers.

Errors (exit 2, sent back to Claude to fix):
- backend: `@staticmethod` (use @classmethod or a utils/ helper)
- backend: `getattr(config, "NAME", default)` (read constance settings directly)
- backend: module-level functions in a `managers/` module (classes only)
- backend/tests: model objects created inline (`.objects.create(...)` etc.; use factories)
- backend and frontend: requirement IDs in test names (put them in a comment)

Warnings (exit 0 with context for Claude; heuristic, may be a false positive):
- comparisons or `case` branches on Activity Type names ("run", "swim", "ride")
- references to per-sport constants such as `ActivityType.RUN`
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import sys
from pathlib import Path

# Backend code targets Python 3.13; parse it with a recent interpreter when we can.
if sys.version_info < (3, 12) and not os.environ.get("CHECK_PATTERNS_REEXEC"):
    for candidate in ("python3.13", "python3.12"):
        exe = shutil.which(candidate)
        if exe:
            os.environ["CHECK_PATTERNS_REEXEC"] = "1"
            os.execv(exe, [exe, *sys.argv])

SPORT_NAMES = {"run", "swim", "ride"}
SPORT_CONSTANTS = {name.upper() for name in SPORT_NAMES}
MODEL_CREATE_METHODS = {
    "create",
    "bulk_create",
    "get_or_create",
    "update_or_create",
    "create_user",
    "create_superuser",
}
PY_REQ_ID_IN_NAME = re.compile(r"(?:^|_)(?:n?fr|c)_(?:[a-z]+_)?\d{3}(?:_|$)")
TS_REQ_ID_IN_NAME = re.compile(
    r"\b(?:describe|it|test)(?:\.\w+)?\(\s*([\"'`])(?:(?!\1).)*?\b(?:N?FR|C)-(?:[A-Z]+-)?\d{3}"
)
TS_SPORT_BRANCH = re.compile(
    r"""(?:[!=]==?\s*["'](?:run|swim|ride)["'])|(?:["'](?:run|swim|ride)["']\s*[!=]==?)"""
    r"""|(?:\bcase\s+["'](?:run|swim|ride)["']\s*:)""",
    re.IGNORECASE,
)
TS_SUFFIXES = {".ts", ".tsx", ".js", ".jsx"}


class Findings:
    """Collects errors and warnings for one file."""

    def __init__(self, rel: str) -> None:
        self.rel = rel
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, line: int, message: str) -> None:
        """Record a rule violation that must be fixed."""
        self.errors.append(f"{self.rel}:{line}: {message}")

    def warn(self, line: int, message: str) -> None:
        """Record a likely violation for Claude to review."""
        self.warnings.append(f"{self.rel}:{line}: {message}")


def is_sport_literal(node: ast.AST) -> bool:
    """Return True if node is a string literal naming a sport."""
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value.lower() in SPORT_NAMES
    )


def check_python(tree: ast.Module, parts: tuple[str, ...], out: Findings) -> None:
    """Run every backend AST check on one parsed module."""
    in_tests = parts[:2] == ("backend", "tests")
    in_managers = "managers" in parts[:-1]
    in_migrations = "migrations" in parts
    is_factories = parts[-1] == "factories.py"

    if in_managers:
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out.error(
                    node.lineno,
                    f"module-level function `{node.name}` in a managers/ module. managers/ holds "
                    "classes only; move pure helpers to the app's utils/.",
                )

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Name) and dec.id == "staticmethod":
                    out.error(
                        dec.lineno,
                        f"`@staticmethod` on `{node.name}`. Use @classmethod, or a module-level "
                        "helper under utils/ if it is reused across classes.",
                    )
            if in_tests and node.name.startswith("test") and PY_REQ_ID_IN_NAME.search(
                node.name.lower()
            ):
                out.error(
                    node.lineno,
                    f"requirement ID in test name `{node.name}`. Name the behaviour; put the ID "
                    "in a `# FR-...` comment if needed.",
                )

        elif isinstance(node, ast.Call):
            func = node.func
            if (
                isinstance(func, ast.Name)
                and func.id == "getattr"
                and node.args
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id == "config"
                and len(node.args) == 3
            ):
                out.error(
                    node.lineno,
                    "`getattr(config, ..., default)`. Settings defined in CONSTANCE_CONFIG are "
                    "read directly, e.g. `config.MY_FLAG`.",
                )
            if (
                in_tests
                and not is_factories
                and isinstance(func, ast.Attribute)
                and func.attr in MODEL_CREATE_METHODS
                and isinstance(func.value, ast.Attribute)
                and func.value.attr == "objects"
            ):
                out.error(
                    node.lineno,
                    f"`.objects.{func.attr}(...)` in a test. Create model objects with the "
                    "model's factory in tests/factories.py.",
                )

        elif isinstance(node, ast.Compare) and not in_migrations:
            operands = [node.left, *node.comparators]
            if any(is_sport_literal(op) for op in operands):
                out.warn(
                    node.lineno,
                    "comparison against an Activity Type name. Activity Types are data: read the "
                    "attribute from the Activity Type definition instead of branching on its name.",
                )

        elif isinstance(node, ast.match_case) and not in_migrations:
            pattern = node.pattern
            if isinstance(pattern, ast.MatchValue) and is_sport_literal(pattern.value):
                out.warn(
                    pattern.lineno,
                    "`case` on an Activity Type name. Read the attribute from the Activity Type "
                    "definition instead of branching on its name.",
                )

        elif (
            isinstance(node, ast.Attribute)
            and node.attr in SPORT_CONSTANTS
            and not in_migrations
        ):
            out.warn(
                node.lineno,
                f"per-sport constant `.{node.attr}`. Do not define or branch on constants for "
                "individual Activity Types.",
            )


def check_frontend(text: str, out: Findings) -> None:
    """Run the frontend regex checks on one source file."""
    for lineno, line in enumerate(text.splitlines(), start=1):
        if TS_REQ_ID_IN_NAME.search(line):
            out.error(
                lineno,
                "requirement ID in a describe/it/test name. Name the behaviour; put the ID in a "
                "comment if needed.",
            )
        if TS_SPORT_BRANCH.search(line):
            out.warn(
                lineno,
                "branch on an Activity Type name. Read color, icon, units and Metrics from the "
                "Activity Type definition instead.",
            )


def main() -> None:
    payload = json.load(sys.stdin)
    raw_path = (payload.get("tool_input") or {}).get("file_path")
    if not raw_path:
        return
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    file = (project / raw_path).resolve()
    if not file.is_file():
        return
    try:
        parts = file.relative_to(project.resolve()).parts
    except ValueError:
        return
    out = Findings("/".join(parts))

    if parts[0] == "backend" and file.suffix == ".py":
        try:
            tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
        except (SyntaxError, UnicodeDecodeError):
            return  # Ruff reports syntax errors.
        check_python(tree, parts, out)
    elif (
        parts[:2] == ("frontend", "src")
        and file.suffix in TS_SUFFIXES
        and not file.name.endswith(".d.ts")
    ):
        check_frontend(file.read_text(encoding="utf-8", errors="replace"), out)
    else:
        return

    if out.errors:
        print("Project rule violations:\n" + "\n".join(out.errors + out.warnings), file=sys.stderr)
        sys.exit(2)
    if out.warnings:
        context = "Check these against the project rules (heuristic):\n" + "\n".join(out.warnings)
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": context,
                    }
                }
            )
        )


if __name__ == "__main__":
    main()
