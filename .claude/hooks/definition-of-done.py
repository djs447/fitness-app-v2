#!/usr/bin/env python3
"""Stop hook: run the definition-of-done checks before Claude finishes a turn.

Runs only the checks for the side (backend/, frontend/) that has uncommitted
changes, and only when those changes differ from the last state that passed.
So a turn that changed nothing costs nothing. If a check fails, Claude is
blocked from stopping and gets the failing output. After MAX_BLOCKS attempts
in one turn it gives up, lets Claude stop and warns the user.

Skips a side whose tooling is not installed yet. Set CLAUDE_SKIP_DOD=1 in the
environment Claude Code runs in to turn the hook off.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MAX_BLOCKS = 3
COMMAND_TIMEOUT_SECONDS = 600
OUTPUT_TAIL_LINES = 60
IGNORED_PARTS = {
    "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", "dist",
}

# The definition of done from CLAUDE.md, per side.
CHECKS = {
    "backend": [
        ["poetry", "run", "ruff", "check", "."],
        ["poetry", "run", "ruff", "format", "--check", "."],
        ["poetry", "run", "mypy", "."],
        ["poetry", "run", "pytest"],
    ],
    "frontend": [
        ["npm", "run", "lint"],
        ["npm", "run", "typecheck"],
        ["npm", "run", "test", "--", "--run"],
        ["npm", "run", "build"],
    ],
}


def git_lines(repo: Path, *args: str) -> list[str]:
    """Run git in repo and return the NUL-separated paths it prints."""
    out = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=False)
    return [p for p in out.stdout.split("\0") if p]


def changed_paths(repo: Path) -> set[str]:
    """Return every uncommitted path: modified, staged, deleted or untracked."""
    has_head = subprocess.run(
        ["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=repo, capture_output=True, check=False
    ).returncode == 0
    paths = set(git_lines(repo, "ls-files", "-z", "--others", "--exclude-standard"))
    if has_head:
        paths |= set(git_lines(repo, "diff", "-z", "--name-only", "HEAD"))
    else:
        paths |= set(git_lines(repo, "diff", "-z", "--name-only", "--cached"))
    return {p for p in paths if not IGNORED_PARTS.intersection(Path(p).parts)}


def fingerprint(repo: Path, paths: list[str]) -> str:
    """Hash the paths with their sizes and modification times."""
    digest = hashlib.sha256()
    for path in sorted(paths):
        file = repo / path
        stat = file.stat() if file.exists() else None
        digest.update(f"{path}\0{stat.st_mtime_ns if stat else 'deleted'}\0{stat.st_size if stat else ''}\n".encode())
    return digest.hexdigest()


def tooling_ready(repo: Path, side: str) -> bool:
    """Return True if the side's project and tools are installed."""
    if side == "backend":
        return (repo / "backend" / "pyproject.toml").exists() and shutil.which("poetry") is not None
    return (repo / "frontend" / "package.json").exists() and (repo / "frontend" / "node_modules").is_dir()


def run_side(repo: Path, side: str) -> list[str]:
    """Run one side's checks in order and return a report per failing command."""
    failures = []
    for cmd in CHECKS[side]:
        try:
            result = subprocess.run(
                cmd, cwd=repo / side, capture_output=True, text=True,
                timeout=COMMAND_TIMEOUT_SECONDS, check=False,
            )
        except subprocess.TimeoutExpired:
            failures.append(f"{side}/: `{' '.join(cmd)}` timed out after {COMMAND_TIMEOUT_SECONDS}s.")
            continue
        if result.returncode != 0:
            tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-OUTPUT_TAIL_LINES:])
            failures.append(f"{side}/: `{' '.join(cmd)}` failed (exit {result.returncode}):\n{tail}")
    return failures


def state_file(repo: Path, session_id: str) -> Path:
    """Return the per-session state file, kept outside the repository."""
    key = hashlib.sha256(f"{repo}\0{session_id}".encode()).hexdigest()[:24]
    folder = Path(tempfile.gettempdir()) / "claude-dod"
    folder.mkdir(exist_ok=True)
    return folder / f"{key}.json"


def main() -> int:
    if os.environ.get("CLAUDE_SKIP_DOD") == "1":
        return 0
    payload = json.load(sys.stdin)
    top = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".",
        capture_output=True, text=True, check=False,
    )
    if top.returncode != 0:
        return 0
    repo = Path(top.stdout.strip())

    store = state_file(repo, payload.get("session_id") or "default")
    state = json.loads(store.read_text()) if store.exists() else {}
    passed: dict[str, str] = state.get("passed", {})
    gave_up: dict[str, str] = state.get("gave_up", {})
    # stop_hook_active is false on the first stop of a turn: start counting again.
    blocks = state.get("blocks", 0) if payload.get("stop_hook_active") else 0

    changed = changed_paths(repo)
    to_run: dict[str, str] = {}
    for side in CHECKS:
        side_paths = [p for p in changed if p.startswith(f"{side}/")]
        if not side_paths or not tooling_ready(repo, side):
            continue
        fp = fingerprint(repo, side_paths)
        if fp not in (passed.get(side), gave_up.get(side)):
            to_run[side] = fp
    if not to_run:
        return 0

    with ThreadPoolExecutor(max_workers=len(to_run)) as pool:
        results = dict(zip(to_run, pool.map(lambda s: run_side(repo, s), to_run)))

    failures: list[str] = []
    for side, side_failures in results.items():
        if side_failures:
            failures += side_failures
        else:
            passed[side] = to_run[side]
            gave_up.pop(side, None)

    if not failures:
        store.write_text(json.dumps({"passed": passed, "gave_up": gave_up, "blocks": 0}))
        return 0

    if blocks >= MAX_BLOCKS:
        for side, side_failures in results.items():
            if side_failures:
                gave_up[side] = to_run[side]
        store.write_text(json.dumps({"passed": passed, "gave_up": gave_up, "blocks": 0}))
        print(json.dumps({
            "systemMessage": (
                f"Definition of done still failing after {MAX_BLOCKS} attempts "
                f"({', '.join(s for s, f in results.items() if f)}). "
                "The work is not done; the checks will run again after the next change."
            )
        }))
        return 0

    store.write_text(json.dumps({"passed": passed, "gave_up": gave_up, "blocks": blocks + 1}))
    print(json.dumps({
        "decision": "block",
        "reason": (
            "The definition of done is not met. Fix these failures, then finish "
            f"(attempt {blocks + 1} of {MAX_BLOCKS}):\n\n" + "\n\n".join(failures)
        ),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
