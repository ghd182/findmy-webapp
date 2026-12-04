#!/usr/bin/env python3
"""PostToolUse checks for edited files.

This project has no linter, no formatter and no CI, and it deploys as a Docker
image, so a syntax error surfaces as a container that will not boot. These are
the checks that used to be run by hand (see .claude/settings.local.json history).

  * .py  -> py_compile, then `ruff check --select F,E9` when ruff is installed
            (F = pyflakes: undefined names, unused imports; E9 = syntax/IO errors).
            Style rules are deliberately excluded: the codebase is not uniformly
            formatted and reformatting it is out of scope for an edit.
  * .js  -> `node --check` when node is available. The frontend has no build
            step, so a syntax error there is otherwise silent until runtime.
  * app/config.py / app/static/sw.js -> remind about the paired version bump.

Exit 2 feeds stderr back to Claude so it can fix the problem immediately.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

CONFIG_PY = "app/config.py"
SW_JS = "app/static/sw.js"

# Hooks inherit the calling shell's cwd, which is NOT necessarily the project
# root, so anchor on this file's own location: <root>/.claude/hooks/<this file>
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def run(cmd, **kw):
    return subprocess.run(
        cmd, capture_output=True, text=True, timeout=60, check=False, **kw
    )


def rel_path(raw: str) -> tuple[Path, str]:
    p = Path(raw)
    if p.is_absolute():
        absolute = p.resolve()
    else:
        from_cwd = (Path.cwd() / p).resolve()
        absolute = from_cwd if from_cwd.exists() else (PROJECT_ROOT / p).resolve()
    try:
        return absolute, absolute.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return absolute, absolute.as_posix()


def check_python(path: Path) -> list[str]:
    problems = []
    result = run([sys.executable, "-m", "py_compile", str(path)])
    if result.returncode != 0:
        problems.append(f"py_compile failed:\n{result.stderr.strip()}")
        return problems  # ruff adds nothing once the file will not parse

    if shutil.which("ruff"):
        # No --select here on purpose: passing it on the command line overrides
        # the pyproject.toml selection *and* its ignore list, which resurrects
        # ~50 pre-existing findings the project has deliberately silenced.
        # pyproject.toml [tool.ruff.lint] is the single source of truth.
        result = run(
            ["ruff", "check", "--no-cache", "--quiet", "--output-format", "concise", str(path)]
        )
        if result.returncode != 0 and result.stdout.strip():
            problems.append(f"ruff:\n{result.stdout.strip()}")
    return problems


def check_js(path: Path) -> list[str]:
    if not shutil.which("node"):
        return []
    result = run(["node", "--check", str(path)])
    if result.returncode != 0:
        return [f"node --check failed:\n{result.stderr.strip()}"]
    return []


def edit_text(tool_input: dict) -> str:
    """Everything the edit is writing, so we can tell what it actually touched."""
    return "\n".join(
        str(tool_input.get(k, ""))
        for k in ("new_string", "content", "old_string", "new_source")
    )


def version_sync_note(rel: str, written: str) -> list[str]:
    """Remind about the paired bump, but only when a version token was touched."""
    token = "APP_VERSION" if rel == CONFIG_PY else "CACHE_NAME"
    if token not in written:
        return []

    root = PROJECT_ROOT
    try:
        config_text = (root / CONFIG_PY).read_text(encoding="utf-8", errors="replace")
        sw_text = (root / SW_JS).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []

    app_version = re.search(r'APP_VERSION\s*=\s*["\']([^"\']+)["\']', config_text)
    cache_name = re.search(r'CACHE_NAME\s*=\s*["\']([^"\']+)["\']', sw_text)
    if not (app_version and cache_name):
        return []

    if rel == CONFIG_PY:
        return [
            f"Version-pair reminder: you changed APP_VERSION (now "
            f"'{app_version.group(1)}'). CACHE_NAME in {SW_JS} is "
            f"'{cache_name.group(1)}' — bump it too, or the service worker keeps "
            f"serving stale assets. The /bump-version skill does both at once."
        ]
    return [
        f"Version-pair reminder: you changed CACHE_NAME (now "
        f"'{cache_name.group(1)}'). Confirm APP_VERSION in {CONFIG_PY} "
        f"('{app_version.group(1)}') was bumped in the same change."
    ]


def main() -> None:
    payload = json.load(sys.stdin)
    tool_input = payload.get("tool_input", {}) or {}
    raw = tool_input.get("file_path") or ""
    if not raw:
        return

    path, rel = rel_path(raw)
    if not path.exists():
        return

    problems: list[str] = []
    suffix = path.suffix.lower()
    if suffix == ".py":
        problems += check_python(path)
    elif suffix == ".js":
        problems += check_js(path)

    if rel in (CONFIG_PY, SW_JS):
        problems += version_sync_note(rel, edit_text(tool_input))

    if problems:
        sys.stderr.write(f"Post-edit checks on {rel}:\n\n" + "\n\n".join(problems) + "\n")
        sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # never block on a broken checker
        sys.stderr.write(f"[post_edit_checks] non-fatal: {exc}\n")
        sys.exit(0)
