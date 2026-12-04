---
mode: agent
description: Bump APP_VERSION and the service worker CACHE_NAME together
---

Bump this project's paired cache-busting versions.

`APP_VERSION` in `app/config.py` is appended as `?v=` to every static URL.
`CACHE_NAME` in `app/static/sw.js` is the service worker's cache key. Bumping
only the first does nothing for users who already have the service worker
installed — it keeps serving the old cache under the old key, so the change looks
like it never shipped.

Steps:

1. Show the current pair:
   ```bash
   python .claude/skills/bump-version/scripts/bump_version.py --check
   ```

2. Choose the new version. The convention is `MAJOR.MINOR.PATCH-slug`, where the
   slug names the change (`2.4.2-geofence-notify-fix`, `2.4.1-cache-buster`).
   Derive the slug from what actually changed; ask me if it is ambiguous.

3. Apply both:
   ```bash
   python .claude/skills/bump-version/scripts/bump_version.py <version>
   ```

4. Show me `git diff app/config.py app/static/sw.js` and confirm both lines
   changed. Do not commit unless I ask.

If a new file was added to `app/static/js/`, also confirm `urlsToCache` in
`sw.js` includes it and that `app/templates/index.html` loads it in the right
position — the frontend has no bundler and script order is load-bearing.
