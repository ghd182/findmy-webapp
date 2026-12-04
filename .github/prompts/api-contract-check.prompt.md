---
mode: agent
description: Cross-check a Flask API change against the web, share page and Android Retrofit clients
---

Check the current diff for API contract drift.

One backend serves three clients, one of which lives in a **different git
repository**:

| Consumer | Location | Talks to |
|---|---|---|
| Web PWA | `app/static/js/api.js` (`window.AppApi`), callers in `ui.js`, `map.js`, `app.js` | `/api/*` |
| Share page | `app/static/js/share_page.js`, `app/templates/share_map.html` | `/public/*` |
| Android scanner | `FindMyforAndroid/app/src/main/java/com/gh182/findmy/network/ApiService.kt`, `repository/ScannerRepository.kt` | `/api/public/scanner/*`, `/api/public/auth/*` |

Breaking the Android client produces no error in this repo, no failing test, and
no compile error — it fails silently at runtime on a shipped APK.

## Method

1. Identify what changed: route path, HTTP method, request body fields, response
   JSON keys, status codes, or auth requirements.

2. Route paths are **not** visible in the route file. Prefixes are applied at
   registration in `app/__init__.py`: `main/routes.py` → `/`, `main/api.py` →
   `/api`, `auth/routes.py` → `/auth`, `public/routes.py` → `/public`,
   `auth_api/routes.py` → `/api/public/auth`, `public_api/routes.py` →
   `/api/public/scanner`. So `@bp.route("/config")` in `public_api` is really
   `/api/public/scanner/config`.

3. Grep each consumer for the affected path and for every JSON key by name. For
   Android, search **only under `FindMyforAndroid/app/src/`** —
   `FindMyforAndroid/codebase_android.txt` is a generated flat dump of the whole
   source tree and doubles every result.

4. On the Kotlin side check: the `@GET`/`@POST` path strings in `ApiService.kt`;
   the Gson data classes in `ScannerRepository.kt` (`ScannerConfigResponse`,
   `ScanReportRequest`, `GenerateTokenRequest`, `GenerateTokenResponse`) field by
   field; nullability (a field that becomes optional server-side but stays
   non-null in Kotlin throws at parse time); and Bearer auth via
   `AuthTokenInterceptor`.

5. `README.md` and `TODO.md` still document the old scanner paths
   (`/api/scanner/report`, `/auth-api/generate_token`). The code is
   authoritative; the docs are stale. Do not change code to match the docs.

## Output

For each consumer, state either "unaffected" with the reason, or the exact
breakage: file, line, the mismatched field or path, and the runtime symptom
(parse exception, 404, silent null). Then give the minimal patch for each side.

If the change cannot be made backward compatible, say so explicitly and propose
an additive migration path (accept both shapes for one release) — users update
the web app and the APK independently.
