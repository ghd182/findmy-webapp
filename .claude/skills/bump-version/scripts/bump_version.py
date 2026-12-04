#!/usr/bin/env python3
"""Bump the two cache-busting version strings together.

  app/config.py    APP_VERSION = "2.4.2-geofence-notify-fix"
  app/static/sw.js const CACHE_NAME = 'findmy-cache-v22-network-first'

APP_VERSION is appended as ?v= to every static URL by the Jinja templates.
CACHE_NAME is the service worker's cache key: if it does not change, the old
worker keeps serving the old assets and the fix appears not to have shipped.

Usage:
  python bump_version.py --check
  python bump_version.py 2.4.3-play-sound
  python bump_version.py --patch play-sound
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CONFIG_PY = Path("app/config.py")
SW_JS = Path("app/static/sw.js")

APP_VERSION_RE = re.compile(r'(APP_VERSION\s*=\s*")([^"]+)(")')
CACHE_NAME_RE = re.compile(r"(CACHE_NAME\s*=\s*')([^']+)(')")
CACHE_PARTS_RE = re.compile(r"^(?P<prefix>.*?-v)(?P<num>\d+)(?:-(?P<slug>.*))?$")


def read(path: Path) -> str:
    if not path.exists():
        sys.exit(f"error: {path} not found. Run this from the repository root.")
    return path.read_text(encoding="utf-8")


def current() -> tuple[str, str, str, str]:
    config_text, sw_text = read(CONFIG_PY), read(SW_JS)
    app_match = APP_VERSION_RE.search(config_text)
    cache_match = CACHE_NAME_RE.search(sw_text)
    if not app_match:
        sys.exit(f"error: could not find APP_VERSION = \"...\" in {CONFIG_PY}")
    if not cache_match:
        sys.exit(f"error: could not find CACHE_NAME = '...' in {SW_JS}")
    return app_match.group(2), cache_match.group(2), config_text, sw_text


def next_cache_name(existing: str, slug: str) -> str:
    parts = CACHE_PARTS_RE.match(existing)
    if not parts:
        sys.exit(
            f"error: CACHE_NAME '{existing}' does not match the expected "
            f"'<prefix>-v<N>[-<slug>]' shape; bump it by hand."
        )
    number = int(parts.group("num")) + 1
    slug = slug or parts.group("slug") or ""
    return f"{parts.group('prefix')}{number}" + (f"-{slug}" if slug else "")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "version",
        nargs="?",
        help="new APP_VERSION, e.g. 2.4.3-play-sound",
    )
    parser.add_argument(
        "--patch",
        metavar="SLUG",
        help="bump the trailing patch number and use SLUG as the description",
    )
    parser.add_argument("--check", action="store_true", help="report, change nothing")
    args = parser.parse_args()

    app_version, cache_name, config_text, sw_text = current()

    if args.check or not (args.version or args.patch):
        print(f"APP_VERSION ({CONFIG_PY}): {app_version}")
        print(f"CACHE_NAME  ({SW_JS}): {cache_name}")
        if not (args.version or args.patch):
            print("\nNothing to do. Pass a version, or --patch SLUG.")
        return 0

    if args.patch:
        base = re.match(r"^(\d+)\.(\d+)\.(\d+)", app_version)
        if not base:
            sys.exit(
                f"error: APP_VERSION '{app_version}' does not start with X.Y.Z, "
                f"so --patch cannot infer the next one. Pass the version explicitly."
            )
        major, minor, patch = (int(g) for g in base.groups())
        new_version = f"{major}.{minor}.{patch + 1}-{args.patch}"
        slug = args.patch
    else:
        new_version = args.version
        slug_match = re.match(r"^\d+\.\d+\.\d+-(.+)$", new_version)
        slug = slug_match.group(1) if slug_match else ""

    new_cache = next_cache_name(cache_name, slug)

    CONFIG_PY.write_text(
        APP_VERSION_RE.sub(lambda m: f"{m.group(1)}{new_version}{m.group(3)}", config_text, count=1),
        encoding="utf-8",
    )
    SW_JS.write_text(
        CACHE_NAME_RE.sub(lambda m: f"{m.group(1)}{new_cache}{m.group(3)}", sw_text, count=1),
        encoding="utf-8",
    )

    print(f"APP_VERSION: {app_version}  ->  {new_version}   ({CONFIG_PY})")
    print(f"CACHE_NAME:  {cache_name}  ->  {new_cache}   ({SW_JS})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
