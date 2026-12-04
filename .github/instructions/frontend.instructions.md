---
applyTo: "app/static/js/**,app/static/css/**,app/templates/**,app/static/sw.js"
---

# Frontend: vanilla JS, no build step

## There is no bundler and no module system

`app/static/js/*.js` are plain scripts that attach globals — `window.AppApi`,
`window.AppState`, `window.AppUI`, `window.AppMap`, and so on. They are loaded
with `defer` from `app/templates/index.html` in a **required order**:

```
config → state → utils → api → map → ui → notifications → app → scanner
```

Adding a file means adding a `<script>` tag in the correct position, using the
existing pattern so it gets cache-busted:

```jinja
<script src="{{ url_for('static', filename='js/yourfile.js', v=APP_VERSION) }}" defer></script>
```

Do not introduce `import`/`export` in these files, and do not add a build tool
without being asked — the deployment path is a Docker image that copies
`app/static` verbatim.

## Cache busting is a pair, and it is manual

| File | String |
|---|---|
| `app/config.py` | `APP_VERSION` — appended as `?v=` to every static URL |
| `app/static/sw.js` | `CACHE_NAME` — the service worker cache key |

Bump **both** or neither. Changing only `APP_VERSION` does nothing for users who
already have the service worker installed: it keeps serving the old cache under
the old key, and the fix appears not to have shipped. Use:

```bash
python .claude/skills/bump-version/scripts/bump_version.py <version>
```

If you add a new static asset, also check `urlsToCache` in `sw.js`.

## API calls

Go through `window.AppApi._fetch` in `app/static/js/api.js`. It adds the
`X-CSRFToken` header automatically for POST/PUT/DELETE/PATCH from the
`<meta name="csrf-token">` tag. A raw `fetch()` for a state-changing request will
be rejected with a 400 CSRF error.

## Theming

Material 3 dynamic theming is generated at runtime from a single seed colour via
Material Color Utilities, with a local fallback module if the CDN copy fails to
load (see the top of `app/static/js/app.js`). When the app runs inside the
Android WebView, the selected accent colour is pushed across a JS bridge to the
native side. Check `isRunningInAndroidApp` before assuming browser-only
behaviour — the web Bluetooth scanner tab is deliberately hidden in the wrapper.
