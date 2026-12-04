#!/usr/bin/env python3
"""Validate the Alembic migration chain for this project's SQLite constraints.

Checks, in order of how badly they bite:

1. Exactly one head. Two heads means `flask db upgrade` fails outright.
2. A linear, fully-connected chain with no orphan or dangling down_revision.
3. SQLite-hostile operations outside `batch_alter_table`. SQLite cannot
   ALTER/DROP a column in place; Alembic emulates it by rebuilding the table,
   but only inside a batch block. Every existing migration here uses batch mode.
4. The revision id hardcoded in entrypoint.sh still exists. That script rewrites
   known-bad `alembic_version` values on container start, and a rebase or squash
   that removes the target id turns every existing deployment into a hard failure.

Usage: python check_migration.py
Exit code 1 if any check fails.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

VERSIONS = Path("migrations/versions")
ENTRYPOINT = Path("entrypoint.sh")

REVISION_RE = re.compile(r"^revision(?::\s*str)?\s*=\s*['\"]([^'\"]+)['\"]", re.M)
DOWN_RE = re.compile(
    r"^down_revision(?::\s*[^=]+)?\s*=\s*(?:['\"]([^'\"]+)['\"]|None)", re.M
)
# Operations SQLite cannot do in place.
UNSAFE_OPS = ("alter_column", "drop_column", "drop_constraint", "create_foreign_key")


def fail(messages: list[str]) -> None:
    for message in messages:
        print(f"FAIL  {message}")


def main() -> int:
    if not VERSIONS.is_dir():
        sys.exit("error: migrations/versions not found. Run from the repository root.")

    scripts = sorted(p for p in VERSIONS.glob("*.py") if not p.name.startswith("__"))
    if not scripts:
        sys.exit("error: no migration scripts found.")

    revisions: dict[str, tuple[str | None, Path]] = {}
    problems: list[str] = []
    warnings: list[str] = []

    for path in scripts:
        text = path.read_text(encoding="utf-8", errors="replace")
        rev_match = REVISION_RE.search(text)
        if not rev_match:
            problems.append(f"{path.name}: no `revision = ...` found")
            continue
        down_match = DOWN_RE.search(text)
        down = down_match.group(1) if down_match else None
        revisions[rev_match.group(1)] = (down, path)

        # --- SQLite batch-mode check -------------------------------------
        batch_bodies = "\n".join(
            re.findall(
                r"with op\.batch_alter_table.*?(?=\n(?:def |with op\.|\Z))",
                text,
                re.S,
            )
        )
        for line_no, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if not stripped.startswith("op."):
                continue
            for unsafe in UNSAFE_OPS:
                if stripped.startswith(f"op.{unsafe}(") and stripped not in batch_bodies:
                    problems.append(
                        f"{path.name}:{line_no}: `op.{unsafe}(...)` outside "
                        f"`with op.batch_alter_table(...)`. SQLite cannot do this in "
                        f"place; wrap it in a batch block."
                    )

    # --- chain integrity -------------------------------------------------
    known = set(revisions)
    children: dict[str, list[str]] = {}
    for rev, (down, path) in revisions.items():
        if down is None:
            continue
        if down not in known:
            problems.append(
                f"{path.name}: down_revision '{down}' does not exist in "
                f"migrations/versions (dangling parent)."
            )
        children.setdefault(down, []).append(rev)

    bases = [r for r, (down, _) in revisions.items() if down is None]
    heads = [r for r in revisions if r not in children]

    if len(bases) != 1:
        problems.append(
            f"expected exactly one base (down_revision = None), found {len(bases)}: "
            f"{', '.join(sorted(bases)) or 'none'}"
        )
    if len(heads) != 1:
        problems.append(
            f"expected exactly one head, found {len(heads)}: {', '.join(sorted(heads))}. "
            f"`flask db upgrade` cannot resolve multiple heads — merge them."
        )
    for parent, kids in children.items():
        if len(kids) > 1:
            problems.append(
                f"revision '{parent}' has {len(kids)} children ({', '.join(kids)}); "
                f"the history must stay linear."
            )

    # --- entrypoint.sh pin ------------------------------------------------
    if ENTRYPOINT.exists():
        pinned = set(re.findall(r"version_num\s*=\s*'([0-9a-f]{6,})'", ENTRYPOINT.read_text(encoding="utf-8")))
        for rev in sorted(pinned):
            if rev not in known:
                problems.append(
                    f"entrypoint.sh rewrites alembic_version to '{rev}', which no "
                    f"longer exists. Every existing deployment will fail to start."
                )
            elif rev in heads:
                warnings.append(
                    f"entrypoint.sh pins '{rev}', which is now the head. That is "
                    f"harmless but means the fixup no longer advances anything."
                )

    # --- report -----------------------------------------------------------
    print(f"Scanned {len(revisions)} migration(s) in {VERSIONS}/")
    if revisions and len(bases) == 1 and len(heads) == 1:
        order, cursor = [], bases[0]
        while cursor:
            order.append(cursor)
            kids = children.get(cursor, [])
            cursor = kids[0] if len(kids) == 1 else None
        print("Chain: " + " -> ".join(order))

    for warning in warnings:
        print(f"WARN  {warning}")
    fail(problems)

    if problems:
        print(f"\n{len(problems)} problem(s) found.")
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
