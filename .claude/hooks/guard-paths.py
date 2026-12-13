#!/usr/bin/env python3
"""PreToolUse hook: block reads and edits of protected files, and misplaced new files.

Reads the hook payload on stdin. Exits 2 with a reason on stderr to block the
tool call; Claude sees the reason. Exits 0 to allow.

Rules enforced:
- frontend/src/api/schema.d.ts is generated: never edit it by hand.
- Secrets (.env, .env.*, *.pem, *.key) are never read or written; .env.example is allowed.
- New Python test files live under backend/tests/.
- New directories under frontend/src/ are lowercase-with-dashes.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import PurePosixPath

GENERATED_SCHEMA = "frontend/src/api/schema.d.ts"
SECRET_SUFFIXES = (".pem", ".key")
ALLOWED_ENV_FILES = {".env.example"}
KEBAB_DIR = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def block(reason: str) -> None:
    """Print the reason for Claude and block the tool call."""
    print(reason, file=sys.stderr)
    sys.exit(2)


def is_secret(name: str) -> bool:
    """Return True if a file name looks like a secrets file."""
    if name in ALLOWED_ENV_FILES:
        return False
    return name == ".env" or name.startswith(".env.") or name.endswith(SECRET_SUFFIXES)


def main() -> None:
    payload = json.load(sys.stdin)
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}
    raw_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw_path:
        return

    project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    abs_path = os.path.normpath(os.path.join(project_dir, raw_path))
    name = os.path.basename(abs_path)

    # Secrets apply everywhere, inside the project or not.
    if is_secret(name):
        block(
            f"Blocked: {name} may hold secrets and must not be read or edited by Claude. "
            "Add new variables to .env.example instead, and ask the user to update their .env."
        )

    if tool not in WRITE_TOOLS:
        return

    rel = os.path.relpath(abs_path, project_dir)
    if rel.startswith(".."):
        return
    rel_posix = PurePosixPath(rel.replace(os.sep, "/"))
    is_new_file = not os.path.exists(abs_path)

    if str(rel_posix) == GENERATED_SCHEMA:
        block(
            f"Blocked: {GENERATED_SCHEMA} is generated from the OpenAPI schema and is never edited "
            "by hand. Change the serializer or view, then run `npm run api:types` in frontend/."
        )

    if is_new_file and re.fullmatch(r"test_.*\.py|.*_test\.py", name):
        if rel_posix.parts[:2] != ("backend", "tests"):
            block(
                f"Blocked: {rel_posix} is a test file outside backend/tests/. Put unit tests under "
                "backend/tests/<app>/, e.g. backend/tests/workouts/test_managers.py."
            )

    if is_new_file and rel_posix.parts[:2] == ("frontend", "src"):
        bad = [d for d in rel_posix.parts[2:-1] if not KEBAB_DIR.match(d)]
        if bad:
            block(
                f"Blocked: directory name(s) {', '.join(bad)} in {rel_posix} must be "
                "lowercase-with-dashes (e.g. components/auth-wizard)."
            )


if __name__ == "__main__":
    main()
