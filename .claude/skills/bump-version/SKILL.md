---
name: bump-version
description: Bump the paired cache-busting versions - APP_VERSION in app/config.py and CACHE_NAME in app/static/sw.js - so a shipped change actually reaches browsers. Use before releasing or rebuilding the Docker image.
disable-model-invocation: true
allowed-tools: Bash, Read, Edit
---

# Bump the app version

This project busts caches manually in **two** places that must move together:

| File | String | Role |
|---|---|---|
| [app/config.py](../../../app/config.py) | `APP_VERSION` | appended as `?v=` to every static URL by the Jinja templates |
| [app/static/sw.js](../../../app/static/sw.js) | `CACHE_NAME` | the service worker's cache key |

Bumping only `APP_VERSION` does nothing for users who already have the service
worker installed: it keeps serving the old cache under the old key, and the
change looks like it never shipped. That is the "my fix isn't showing up" bug.

## Steps

1. Check the current pair:

   ```bash
   python .claude/skills/bump-version/scripts/bump_version.py --check
   ```

2. Pick the new version. The convention in this repo is `MAJOR.MINOR.PATCH-slug`
   where the slug names the change (`2.4.2-geofence-notify-fix`,
   `2.4.1-cache-buster`). Derive the slug from what actually changed in this
   session — ask the user if it is ambiguous.

3. Bump both:

   ```bash
   python .claude/skills/bump-version/scripts/bump_version.py 2.4.3-play-sound
   # or, to increment the patch number automatically:
   python .claude/skills/bump-version/scripts/bump_version.py --patch play-sound
   ```

   `CACHE_NAME` keeps its `findmy-cache-v<N>-<slug>` shape with `<N>` incremented.

4. Show the user the diff (`git diff app/config.py app/static/sw.js`) and confirm
   both lines changed. Do not commit unless asked.

## Notes

- If the service worker's cached asset **list** changed (a new file in
  `app/static/js/`), check that `urlsToCache` in `sw.js` includes it, and that
  `index.html` loads it in the right position — the frontend has no bundler and
  script order is load-bearing.
- A Docker redeploy is what actually ships this: `docker compose up -d --build`.
