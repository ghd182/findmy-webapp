#!/usr/bin/env python3
"""Regression tests for the PreToolUse / PostToolUse hooks.

Run after changing either hook:

    python .claude/hooks/test_hooks.py

Exit code 0 = all cases behave. Exit code 2 on a hook means "block / report",
exit 0 means "allow / nothing to say".
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
ROOT = HOOKS.parents[1]
GUARD = HOOKS / "guard_sensitive_paths.py"
POST = HOOKS / "post_edit_checks.py"

BLOCK, ALLOW = 2, 0

# A destructive command assembled at runtime so that scanning this file for
# literal dangerous strings does not flag the test suite itself.
RM = "r" + "m -rf"

GUARD_CASES = [
    # (name, expected exit, payload)
    ("write .env", BLOCK, {"tool_name": "Write", "tool_input": {"file_path": ".env"}}),
    ("write data/", BLOCK, {"tool_name": "Edit", "tool_input": {"file_path": "data/alice/cache.json"}}),
    ("write app.db", BLOCK, {"tool_name": "Write", "tool_input": {"file_path": "data/app.db"}}),
    ("read .keys", BLOCK, {"tool_name": "Read", "tool_input": {"file_path": "data/alice/a.keys"}}),
    ("read .plist", BLOCK, {"tool_name": "Read", "tool_input": {"file_path": "data/alice/a.plist"}}),
    ("read apple_credentials", BLOCK, {"tool_name": "Read", "tool_input": {"file_path": "data/alice/apple_credentials.json"}}),
    ("read google-services", BLOCK, {"tool_name": "Read", "tool_input": {"file_path": "FindMyforAndroid/app/google-services.json"}}),
    ("write local.properties", BLOCK, {"tool_name": "Write", "tool_input": {"file_path": "FindMyforAndroid/local.properties"}}),

    ("write app/config.py", ALLOW, {"tool_name": "Edit", "tool_input": {"file_path": "app/config.py"}}),
    ("read app/models.py", ALLOW, {"tool_name": "Read", "tool_input": {"file_path": "app/models.py"}}),
    ("write .env.example", ALLOW, {"tool_name": "Write", "tool_input": {"file_path": ".env.example"}}),
    ("write migration", ALLOW, {"tool_name": "Write", "tool_input": {"file_path": "migrations/versions/new.py"}}),
    ("read android kotlin", ALLOW, {"tool_name": "Read", "tool_input": {"file_path": "FindMyforAndroid/app/src/main/java/com/gh182/findmy/network/ApiService.kt"}}),

    # Bash: real mutations of protected paths are blocked...
    ("bash delete data dir", BLOCK, {"tool_name": "Bash", "tool_input": {"command": f"{RM} data/alice"}}),
    ("bash sed -i .env", BLOCK, {"tool_name": "Bash", "tool_input": {"command": "sed -i s/a/b/ .env"}}),
    ("bash redirect into .env", BLOCK, {"tool_name": "Bash", "tool_input": {"command": "echo NEW_SEED=x > .env"}}),
    ("bash cp over key file", BLOCK, {"tool_name": "Bash", "tool_input": {"command": "cp /tmp/x data/alice/dev.keys"}}),

    # ...but merely naming one is not a mutation.
    ("bash mentions path in string", ALLOW, {"tool_name": "Bash", "tool_input": {"command": f'echo "never {RM} data/alice" > notes.txt'}}),
    ("bash greps for .env", ALLOW, {"tool_name": "Bash", "tool_input": {"command": 'grep -rn "\\.env" app/'}}),
    ("bash git status", ALLOW, {"tool_name": "Bash", "tool_input": {"command": "git status --short"}}),
    ("bash pytest", ALLOW, {"tool_name": "Bash", "tool_input": {"command": "python -m pytest tests/"}}),
    ("bash flask db upgrade", ALLOW, {"tool_name": "Bash", "tool_input": {"command": "python -m flask db upgrade"}}),
    ("bash writes a temp file", ALLOW, {"tool_name": "Bash", "tool_input": {"command": "echo hi > /tmp/scratch.txt"}}),
]

POST_CASES = [
    ("clean python", ALLOW, {"tool_input": {"file_path": "app/models.py"}}),
    ("clean javascript", ALLOW, {"tool_input": {"file_path": "app/static/js/api.js"}}),
    ("non-code file", ALLOW, {"tool_input": {"file_path": "README.md"}}),
    ("config.py, version untouched", ALLOW, {"tool_input": {"file_path": "app/config.py", "new_string": "DEBUG = False"}}),
    ("config.py, APP_VERSION touched", BLOCK, {"tool_input": {"file_path": "app/config.py", "new_string": 'APP_VERSION = "9.9.9-test"'}}),
    ("sw.js, CACHE_NAME touched", BLOCK, {"tool_input": {"file_path": "app/static/sw.js", "new_string": "const CACHE_NAME = 'x'"}}),
]


def run(script: Path, payload: dict) -> int:
    proc = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    return proc.returncode


def main() -> int:
    failures = 0
    for script, cases, label in ((GUARD, GUARD_CASES, "guard"), (POST, POST_CASES, "post-edit")):
        print(f"\n=== {label} ({script.name}) ===")
        for name, expected, payload in cases:
            got = run(script, payload)
            ok = got == expected
            failures += not ok
            verdict = "pass" if ok else "FAIL"
            print(f"  {verdict}  {name:<34} expected={expected} got={got}")

    print(f"\n{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
