#!/usr/bin/env python3
"""PreToolUse guard: refuse writes (and secret reads) under protected paths.

This repo keeps live secrets in the working tree:
  * .env                      -> SECRET_SEED / FERNET_SEED / VAPID_SEED
  * data/<user>/*.keys|*.plist-> Find My private key material (locates real trackers)
  * data/<user>/apple_credentials.json, data/app.db
  * FindMyforAndroid/**/google-services.json, local.properties

Rotating a seed silently invalidates every stored Fernet-encrypted Apple password
and every push subscription, so edits here are never routine.

Contract: read the hook payload on stdin, exit 2 + stderr to block the call.
Any unexpected failure exits 0 (fail-open) so a broken guard never wedges a session.
"""

import fnmatch
import json
import re
import sys
from pathlib import Path

# Writes are refused anywhere in here.
NO_WRITE = (
    ".env",
    ".env.*",
    "data",
    "data/**",
    "**/*.keys",
    "**/*.plist",
    "**/*.pem",
    "**/*.key",
    "**/*.record",
    "**/google-services.json",
    "**/local.properties",
    "**/*.db",
    "**/*.sqlite",
    "**/*.sqlite3",
)

# Reads are refused only for actual credential/key material, so that ordinary
# code navigation stays unobstructed.
NO_READ = (
    ".env",
    ".env.*",
    "**/*.keys",
    "**/*.plist",
    "**/*.pem",
    "**/*.key",
    "**/*.record",
    "**/apple_credentials.json",
    "**/google-services.json",
    "**/local.properties",
)

# Templates and samples carry no secrets and stay editable.
ALLOW = (
    ".env.example",
    ".env.sample",
    "**/*.example",
    "**/*.template",
    "migrations/script.py.mako",
)

WRITE_TOOLS = {"Edit", "Write", "NotebookEdit", "MultiEdit"}
READ_TOOLS = {"Read", "NotebookRead"}

# Hooks inherit the calling shell's cwd, which is NOT necessarily the project
# root, so anchor on this file's own location: <root>/.claude/hooks/<this file>
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Commands whose *arguments* are things they mutate. Checking arguments rather
# than scanning the whole command line keeps a mere mention of a protected path
# (inside a quoted string, a grep pattern, a heredoc) from tripping the guard.
DESTRUCTIVE = {
    "rm", "mv", "cp", "chmod", "chown", "truncate", "shred", "dd", "tee",
    "sqlite3", "unlink", "rmdir",
}
REDIRECT_RE = re.compile(r">>?\s*([^\s;|&<>]+)")
STATEMENT_SPLIT_RE = re.compile(r"(?:\|\||&&|[;\n|&])")
ASSIGNMENT_RE = re.compile(r"^\w+=")


def relative(path_str: str) -> str:
    """Project-relative, forward-slashed path. Stays absolute if outside the repo."""
    try:
        p = Path(path_str.strip().strip('"').strip("'")).expanduser()
        if p.is_absolute():
            resolved = p.resolve()
        else:
            # A bare relative path may be meant against the shell cwd or the repo
            # root; prefer whichever actually exists, defaulting to the root.
            from_cwd = (Path.cwd() / p).resolve()
            from_root = (PROJECT_ROOT / p).resolve()
            resolved = from_cwd if from_cwd.exists() else from_root
        try:
            return resolved.relative_to(PROJECT_ROOT).as_posix()
        except ValueError:
            return resolved.as_posix()
    except Exception:
        return path_str.replace("\\", "/")


def matches(rel: str, patterns) -> bool:
    # fnmatch does not treat '/' specially, so 'data/**' also covers 'data/x/y'.
    return any(
        fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel, pat.rstrip("/*") )
        for pat in patterns
    )


def protected(rel: str, patterns) -> bool:
    if matches(rel, ALLOW):
        return False
    if any(fnmatch.fnmatch(rel, pat) for pat in patterns):
        return True
    # Directory prefixes: 'data' should shield 'data/alice/cache.json'.
    return any(
        rel == pat or rel.startswith(pat.rstrip("/*").rstrip("/") + "/")
        for pat in patterns
        if "*" not in pat
    )


def block(reason: str) -> None:
    sys.stderr.write(reason)
    sys.exit(2)


def main() -> None:
    payload = json.load(sys.stdin)
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {}) or {}

    if tool in WRITE_TOOLS or tool in READ_TOOLS:
        target = (
            tool_input.get("file_path")
            or tool_input.get("notebook_path")
            or tool_input.get("path")
            or ""
        )
        if not target:
            return
        rel = relative(target)
        writing = tool in WRITE_TOOLS
        if protected(rel, NO_WRITE if writing else NO_READ):
            verb = "Writing to" if writing else "Reading"
            block(
                f"BLOCKED by .claude/hooks/guard_sensitive_paths.py\n"
                f"{verb} '{rel}' is not allowed. This path holds live secrets or Find My "
                f"key material (see the Gotchas section of CLAUDE.md).\n"
                f"If the user explicitly asked for this, tell them to make the change "
                f"themselves, or to edit the NO_WRITE/NO_READ lists in the hook.\n"
            )
        return

    if tool == "Bash":
        command = tool_input.get("command", "") or ""
        for statement in STATEMENT_SPLIT_RE.split(command):
            statement = statement.strip()
            if not statement:
                continue

            targets: list[str] = []
            # Anything on the receiving end of a redirect is being written.
            targets += REDIRECT_RE.findall(statement)

            words = [w for w in statement.split() if not ASSIGNMENT_RE.match(w)]
            if words:
                argv0 = Path(words[0].strip("'\"")).name.lower()
                if argv0 in DESTRUCTIVE:
                    targets += [w for w in words[1:] if not w.startswith("-")]
                elif argv0 == "sed" and re.search(r"(?:^|\s)-[a-z]*i", statement):
                    targets += [w for w in words[1:] if not w.startswith("-")][1:]

            for token in targets:
                token = token.strip("'\"")
                if not token or ("." not in token and "/" not in token):
                    continue
                rel = relative(token)
                if protected(rel, NO_WRITE):
                    block(
                        f"BLOCKED by .claude/hooks/guard_sensitive_paths.py\n"
                        f"This command modifies '{rel}', which holds live secrets or Find "
                        f"My key material (see CLAUDE.md > Gotchas).\n"
                        f"Statement: {statement}\n"
                    )


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # fail open: a broken guard must not block work
        sys.stderr.write(f"[guard_sensitive_paths] non-fatal: {exc}\n")
        sys.exit(0)
