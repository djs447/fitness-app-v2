#!/usr/bin/env python3
"""Commit gate: check a commit before it is made.

Checks:
1. The message is a Conventional Commit with a known scope, and keeps
   requirement IDs out of the header (they go in a `Refs:` footer).
2. No secrets are staged: secret files, private keys, tokens, hardcoded passwords.
   Also runs gitleaks when it is installed. Matched values are never printed.
3. Schema drift: serializer or view changes are committed together with the
   regenerated frontend/src/api/schema.d.ts.
4. Every environment variable newly read in backend code is listed in .env.example.

Two ways to run it:
- Claude Code PreToolUse hook on Bash (payload on stdin). Acts only on `git commit`
  commands; exits 2 with the reasons to block the command.
- git `commit-msg` hook: `commit-gate.py --commit-msg <file>`; exits 1 to block.
"""

from __future__ import annotations

import json
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

# ---- Configuration -----------------------------------------------------------

COMMIT_TYPES = {
    "feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert",
}
DJANGO_APPS = {"accounts", "social", "workouts", "interactions", "profiles"}
# Frontend areas besides the folders under frontend/src/features/, which are added at run time.
FRONTEND_AREAS = {"frontend", "api", "ui", "shared", "routing"}
# Changes that belong to no single app or area.
REPO_SCOPES = {"backend", "claude", "docs", "adr", "deps", "ci", "config", "repo"}

SCHEMA_PATH = "frontend/src/api/schema.d.ts"
SECRET_FILE_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".keystore")
SECRET_FILE_NAMES = {"id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials.json"}
PLACEHOLDER = re.compile(
    r"change[-_]?me|example|dummy|placeholder|your[-_]|xxx|<[^>]*>|\$\{|fake|redacted|\.\.\.",
    re.IGNORECASE,
)

# Named token formats. Each is (description, pattern).
TOKEN_PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Stripe live key", re.compile(r"\b[rs]k_live_[0-9a-zA-Z]{20,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}")),
    ("OpenAI-style API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}\b")),
]
# A secret-looking name assigned a quoted literal, e.g. SECRET_KEY = "...".
ASSIGNED_SECRET = re.compile(
    r"""(?i)\b\w*(?:secret|passw(?:or)?d|token|api[_-]?key|private[_-]?key)\w*["']?\s*[:=]\s*"""
    r"""(?P<q>["'])(?P<value>[^"'\s]{8,})(?P=q)"""
)
# A secret-looking name in an env file, e.g. SECRET_KEY=abc.
ENV_FILE_SECRET = re.compile(
    r"^\s*(?:export\s+)?\w*(?:SECRET|PASSWORD|TOKEN|API_KEY|PRIVATE_KEY)\w*\s*=\s*(?P<value>\S+)"
)
# Credentials inside a URL, e.g. postgres://user:<password>@host/db.
URL_CREDENTIALS = re.compile(r"://[^/\s:@]+:(?P<value>[^/\s@]+)@(?P<host>[^/\s:]+)")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}

# Environment variables read in backend code.
ENV_READ = re.compile(
    r"""\benv(?:\.\w+)?\(\s*["'](?P<a>[A-Z][A-Z0-9_]*)["']"""
    r"""|\bos\.environ(?:\.get\(|\[)\s*["'](?P<b>[A-Z][A-Z0-9_]*)["']"""
    r"""|\bos\.getenv\(\s*["'](?P<c>[A-Z][A-Z0-9_]*)["']"""
)
REQ_ID = re.compile(r"\b(?:N?FR|C)-(?:[A-Z]+-)?\d{3}\b")


# ---- Git helpers -------------------------------------------------------------


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a git command in repo and capture its output."""
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=False
    )


@dataclass
class Change:
    """What the commit will contain: changed paths and added lines per path."""

    paths: set[str] = field(default_factory=set)
    added: dict[str, list[tuple[int, str]]] = field(default_factory=dict)


def collect_change(repo: Path, include_unstaged: bool) -> Change:
    """Read the staged diff, or the diff against HEAD for `git commit -a`."""
    has_head = git(repo, "rev-parse", "--verify", "-q", "HEAD").returncode == 0
    base = ["HEAD"] if include_unstaged and has_head else ["--cached"]
    change = Change()
    names = git(repo, "diff", *base, "--name-only", "--diff-filter=ACMRD", "-z")
    change.paths = {p for p in names.stdout.split("\0") if p}

    diff = git(repo, "diff", *base, "--no-color", "--no-ext-diff", "-U0", "--diff-filter=ACMR")
    current: str | None = None
    lineno = 0
    for line in diff.stdout.splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            current = target[2:] if target.startswith("b/") else None
            continue
        hunk = re.match(r"^@@ -\S+ \+(\d+)", line)
        if hunk:
            lineno = int(hunk.group(1))
            continue
        if current and line.startswith("+"):
            change.added.setdefault(current, []).append((lineno, line[1:]))
            lineno += 1
    return change


def read_env_example_keys(repo: Path, include_unstaged: bool) -> set[str] | None:
    """Return every key in the committed .env.example files, or None if there are none."""
    listed = git(repo, "ls-files", "-z", "--", ".env.example", "*/.env.example")
    paths = [p for p in listed.stdout.split("\0") if p]
    if not paths:
        return None
    keys: set[str] = set()
    for path in paths:
        if include_unstaged:
            file = repo / path
            text = file.read_text(encoding="utf-8", errors="replace") if file.exists() else ""
        else:
            text = git(repo, "show", f":{path}").stdout
        for line in text.splitlines():
            match = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
            if match:
                keys.add(match.group(1))
    return keys


# ---- Checks ------------------------------------------------------------------


def allowed_scopes(repo: Path) -> set[str]:
    """Return every scope a commit may use."""
    features = repo / "frontend" / "src" / "features"
    feature_dirs = {p.name for p in features.iterdir() if p.is_dir()} if features.is_dir() else set()
    return DJANGO_APPS | FRONTEND_AREAS | REPO_SCOPES | feature_dirs


def check_message(message: str, repo: Path) -> list[str]:
    """Check the commit message against the project's Conventional Commits rules."""
    lines = [ln for ln in message.splitlines() if not ln.startswith("#")]
    header = next((ln.strip() for ln in lines if ln.strip()), "")
    if not header or re.match(r"^(Merge |Revert \"|fixup! |squash! |amend! )", header):
        return []
    match = re.match(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]*)\))?(?P<bang>!)?: (?P<subject>\S.*)$", header)
    if not match:
        return [
            f"Commit header `{header}` is not a Conventional Commit. Use `type(scope): summary`, "
            "e.g. `feat(workouts): read start time from FIT files`."
        ]
    problems = []
    if match["type"] not in COMMIT_TYPES:
        problems.append(f"Commit type `{match['type']}` is not one of: {', '.join(sorted(COMMIT_TYPES))}.")
    scopes = allowed_scopes(repo)
    if not match["scope"]:
        problems.append(
            "Commit header has no scope. Use the Django app or frontend area, e.g. "
            f"`{match['type']}(workouts): ...`. Allowed: {', '.join(sorted(scopes))}."
        )
    else:
        unknown = [s.strip() for s in match["scope"].split(",") if s.strip() not in scopes]
        if unknown:
            problems.append(
                f"Unknown scope `{', '.join(unknown)}`. Allowed: {', '.join(sorted(scopes))}. "
                "Edit the scope lists at the top of .claude/hooks/commit-gate.py to add one."
            )
    if REQ_ID.search(header):
        problems.append("Requirement IDs go in a footer, e.g. `Refs: FR-WKT-002`, not in the header.")
    return problems


def is_secret_file(path: str) -> bool:
    """Return True if a path names a file that typically holds secrets."""
    name = PurePosixPath(path).name
    if name.endswith(".example") or name.endswith(".sample") or name.endswith(".template"):
        return False
    return (
        name == ".env"
        or name.startswith(".env.")
        or name.endswith(SECRET_FILE_SUFFIXES)
        or name in SECRET_FILE_NAMES
    )


def is_test_path(path: str) -> bool:
    """Return True for test code, where fake credentials are expected."""
    parts = PurePosixPath(path).parts
    name = parts[-1]
    return "tests" in parts or name.startswith("test_") or ".test." in name or ".spec." in name


def check_secrets(change: Change, repo: Path, include_unstaged: bool) -> list[str]:
    """Scan the commit for secrets. Reports locations and kinds only, never values."""
    problems = [
        f"{p}: this file type holds secrets and must not be committed. Unstage it "
        "(`git restore --staged`) and make sure .gitignore covers it."
        for p in sorted(change.paths)
        if is_secret_file(p) and p in change.added
    ]
    for path, lines in change.added.items():
        is_env_file = PurePosixPath(path).name.startswith(".env")
        for lineno, text in lines:
            found = [desc for desc, pattern in TOKEN_PATTERNS if pattern.search(text)]
            assigned = ASSIGNED_SECRET.search(text)
            if assigned and not is_test_path(path) and not PLACEHOLDER.search(assigned["value"]):
                found.append("hardcoded secret value")
            env_secret = ENV_FILE_SECRET.match(text) if is_env_file else None
            if env_secret and not PLACEHOLDER.search(env_secret["value"]):
                found.append("secret value in an env file (use a placeholder in .env.example)")
            url = URL_CREDENTIALS.search(text)
            if (
                url
                and url["host"] not in LOCAL_HOSTS
                and not PLACEHOLDER.search(url["value"])
                and not is_test_path(path)
            ):
                found.append("credentials in a URL")
            problems.extend(f"{path}:{lineno}: possible {kind}." for kind in found)

    gitleaks = shutil.which("gitleaks")
    if gitleaks:
        args = [gitleaks, "protect", "--redact", "--no-banner", "-v"]
        if not include_unstaged:
            args.append("--staged")
        result = subprocess.run(args, cwd=repo, capture_output=True, text=True, check=False)
        if result.returncode == 1:
            problems.append(f"gitleaks found leaks (values redacted):\n{result.stdout}{result.stderr}")
    if problems:
        problems.append(
            "Remove the secret from the change. Read it from the environment with django-environ "
            "and list the variable in .env.example with a placeholder."
        )
    return problems


def is_api_surface(path: str) -> bool:
    """Return True if a backend path defines serializers or views."""
    parts = PurePosixPath(path).parts
    if parts[0] != "backend" or "tests" in parts or "migrations" in parts:
        return False
    return parts[-1] in {"serializers.py", "views.py"} or any(
        d in {"serializers", "views"} for d in parts[:-1]
    )


def check_schema_drift(change: Change, repo: Path) -> list[str]:
    """Require the regenerated API types alongside serializer and view changes."""
    if not (repo / "frontend" / "package.json").exists():
        return []
    surface = sorted(p for p in change.paths if is_api_surface(p))
    if surface and SCHEMA_PATH not in change.paths:
        return [
            f"Serializers or views changed ({', '.join(surface)}) but {SCHEMA_PATH} is not in "
            "this commit. Run `npm run api:types` in frontend/ and commit both sides together. "
            "If the API schema really did not change, stage the file anyway to confirm."
        ]
    return []


def check_env_example(change: Change, repo: Path, include_unstaged: bool) -> list[str]:
    """Require every newly read environment variable to be listed in .env.example."""
    used: dict[str, str] = {}
    for path, lines in change.added.items():
        if not path.startswith("backend/") or not path.endswith(".py") or is_test_path(path):
            continue
        for lineno, text in lines:
            for match in ENV_READ.finditer(text):
                name = match["a"] or match["b"] or match["c"]
                used.setdefault(name, f"{path}:{lineno}")
    if not used:
        return []
    keys = read_env_example_keys(repo, include_unstaged)
    if keys is None:
        return [
            f"Backend code reads {', '.join(sorted(used))} but no .env.example is committed. "
            "Add .env.example listing every variable, in this commit."
        ]
    missing = sorted(name for name in used if name not in keys)
    return [
        f"{used[name]}: `{name}` is read from the environment but is not in .env.example. "
        "Add it there in this commit."
        for name in missing
    ]


def run_checks(repo: Path, message: str | None, include_unstaged: bool) -> list[str]:
    """Run every check and return the problems found."""
    change = collect_change(repo, include_unstaged)
    problems = check_message(message, repo) if message is not None else []
    problems += check_secrets(change, repo, include_unstaged)
    problems += check_schema_drift(change, repo)
    problems += check_env_example(change, repo, include_unstaged)
    return problems


# ---- Parsing a `git commit` command ------------------------------------------

SEPARATORS = {"&&", "||", ";", "|", "&"}


@dataclass
class CommitCommand:
    """What the hook needs to know about a `git commit` command."""

    repo_arg: str | None = None
    message: str | None = None
    include_unstaged: bool = False
    stages_first: bool = False


def parse_commit(command: str, cwd: Path) -> CommitCommand | None:
    """Find a `git commit` in a shell command and pull out its message and flags."""
    if not re.search(r"\bgit\b(?:\s+-C\s+\S+)?\s+commit\b", command):
        return None
    result = CommitCommand()
    heredoc = re.search(r"<<-?\s*['\"]?(\w+)['\"]?\n(.*?)\n\s*\1\b", command, re.DOTALL)
    without_heredoc = re.sub(
        r"\"?\$\(cat\s*<<-?\s*['\"]?(\w+)['\"]?\n.*?\n\s*\1\s*\)\"?",
        "HEREDOC",
        command,
        flags=re.DOTALL,
    )
    try:
        tokens = shlex.split(without_heredoc)
    except ValueError:
        tokens = command.split()

    i = 0
    seen_git = False
    while i < len(tokens):
        tok = tokens[i]
        if tok == "git":
            seen_git = True
        elif seen_git and tok == "-C" and i + 1 < len(tokens):
            result.repo_arg = tokens[i + 1]
            i += 1
        elif seen_git and tok in {"add", "rm", "mv"}:
            result.stages_first = True
            seen_git = False
        elif seen_git and tok == "commit":
            break
        elif tok in SEPARATORS:
            seen_git = False
            result.repo_arg = None
        i += 1

    messages: list[str] = []
    i += 1
    while i < len(tokens) and tokens[i] not in SEPARATORS:
        tok = tokens[i]
        value: str | None = None
        if tok in {"-m", "--message", "-F", "--file"} and i + 1 < len(tokens):
            value, i = tokens[i + 1], i + 1
            flag = tok
        elif tok.startswith(("--message=", "--file=")):
            flag, value = tok.split("=", 1)
        elif tok == "--all":
            result.include_unstaged = True
        elif re.fullmatch(r"-[a-zA-Z]+", tok):
            chars = tok[1:]
            if "a" in chars:
                result.include_unstaged = True
            if chars.endswith("m") and i + 1 < len(tokens):
                value, i, flag = tokens[i + 1], i + 1, "-m"
            elif "m" in chars:
                value, flag = chars[chars.index("m") + 1 :], "-m"
        if value is not None:
            if flag in {"-F", "--file"}:
                if value != "-" and (cwd / value).is_file():
                    messages.append((cwd / value).read_text(encoding="utf-8", errors="replace"))
            elif value == "HEREDOC" and heredoc:
                messages.append(heredoc.group(2))
            else:
                messages.append(value)
        i += 1
    if messages:
        result.message = "\n\n".join(messages)
    elif heredoc:
        result.message = heredoc.group(2)
    return result


# ---- Entry points ------------------------------------------------------------


def repo_root(start: Path) -> Path | None:
    """Return the top of the git repository containing start."""
    top = git(start, "rev-parse", "--show-toplevel")
    return Path(top.stdout.strip()) if top.returncode == 0 else None


def claude_hook() -> int:
    """Run as a Claude Code PreToolUse hook on Bash commands."""
    payload = json.load(sys.stdin)
    command = (payload.get("tool_input") or {}).get("command") or ""
    cwd = Path(payload.get("cwd") or ".")
    commit = parse_commit(command, cwd)
    if commit is None:
        return 0
    if commit.stages_first:
        print(
            "Run `git add` (or rm/mv) as its own command first, then `git commit` separately, so "
            "the commit gate can check exactly what will be committed.",
            file=sys.stderr,
        )
        return 2
    start = (cwd / commit.repo_arg) if commit.repo_arg else cwd
    repo = repo_root(start)
    if repo is None:
        return 0
    problems = run_checks(repo, commit.message, commit.include_unstaged)
    if problems:
        print("Commit blocked by the commit gate:\n- " + "\n- ".join(problems), file=sys.stderr)
        return 2
    return 0


def git_commit_msg_hook(message_file: str) -> int:
    """Run as a git `commit-msg` hook."""
    repo = repo_root(Path.cwd())
    if repo is None:
        return 0
    message = Path(message_file).read_text(encoding="utf-8", errors="replace")
    problems = run_checks(repo, message, include_unstaged=False)
    if problems:
        print("Commit blocked by the commit gate:\n- " + "\n- ".join(problems), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--commit-msg":
        sys.exit(git_commit_msg_hook(sys.argv[2]))
    sys.exit(claude_hook())
