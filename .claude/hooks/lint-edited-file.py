#!/usr/bin/env python3
"""PostToolUse hook: format and lint the file Claude just edited.

- backend/**/*.py: `ruff format`, then `ruff check --fix` (via Poetry).
- frontend/**/*.{ts,tsx,js,jsx}: `prettier --write`, then `eslint --fix`.
- frontend/**/*.{css,json,md}: `prettier --write`.

Uses the project's own tools only (backend Poetry env, frontend node_modules/.bin);
does nothing if they are not installed yet. Exits 2 with the remaining problems on
stderr so Claude fixes them; exits 0 when the file is clean.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ESLINT_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
PRETTIER_ONLY_SUFFIXES = {".css", ".json", ".md"}
TIMEOUT_SECONDS = 90


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run a command in cwd and capture its output."""
    return subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=False
    )


def report(problems: list[str]) -> None:
    """Send problems back to Claude, or exit cleanly."""
    if problems:
        print("\n\n".join(problems), file=sys.stderr)
        sys.exit(2)


def lint_backend(backend: Path, file: Path) -> None:
    """Format and lint one backend Python file with Ruff."""
    if not (backend / "pyproject.toml").exists() or not shutil.which("poetry"):
        return
    rel = str(file.relative_to(backend))
    if run(["poetry", "run", "ruff", "--version"], backend).returncode != 0:
        return  # Ruff not installed in the Poetry env yet.
    problems = []
    fmt = run(["poetry", "run", "ruff", "format", rel], backend)
    if fmt.returncode != 0:
        problems.append(f"ruff format failed on {rel}:\n{fmt.stdout}{fmt.stderr}")
    check = run(["poetry", "run", "ruff", "check", "--fix", rel], backend)
    if check.returncode != 0:
        problems.append(f"ruff check found problems in {rel}:\n{check.stdout}{check.stderr}")
    report(problems)


def lint_frontend(frontend: Path, file: Path) -> None:
    """Format and lint one frontend file with Prettier and ESLint."""
    bin_dir = frontend / "node_modules" / ".bin"
    prettier, eslint = bin_dir / "prettier", bin_dir / "eslint"
    rel = str(file.relative_to(frontend))
    suffix = file.suffix
    problems = []
    if prettier.exists() and (suffix in ESLINT_SUFFIXES or suffix in PRETTIER_ONLY_SUFFIXES):
        fmt = run([str(prettier), "--write", "--ignore-unknown", rel], frontend)
        if fmt.returncode != 0:
            problems.append(f"prettier failed on {rel}:\n{fmt.stdout}{fmt.stderr}")
    if eslint.exists() and suffix in ESLINT_SUFFIXES:
        check = run([str(eslint), "--fix", "--no-warn-ignored", rel], frontend)
        if check.returncode != 0:
            problems.append(f"eslint found problems in {rel}:\n{check.stdout}{check.stderr}")
    report(problems)


def main() -> None:
    payload = json.load(sys.stdin)
    tool_input = payload.get("tool_input") or {}
    raw_path = tool_input.get("file_path")
    if not raw_path:
        return
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    file = (project / raw_path).resolve()
    if not file.is_file():
        return
    try:
        rel_parts = file.relative_to(project.resolve()).parts
    except ValueError:
        return  # Outside the project.

    try:
        if rel_parts[0] == "backend" and file.suffix == ".py":
            lint_backend(project / "backend", file)
        elif rel_parts[0] == "frontend" and "node_modules" not in rel_parts:
            lint_frontend(project / "frontend", file)
    except subprocess.TimeoutExpired as exc:
        print(f"Lint hook timed out after {TIMEOUT_SECONDS}s: {exc.cmd}", file=sys.stderr)


if __name__ == "__main__":
    main()
