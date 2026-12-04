---
name: api-contract-checker
description: Cross-checks a Flask API change against all three of its consumers - the web JS client, the share page, and the Kotlin Retrofit client in the FindMyforAndroid submodule. Use after changing any route in app/main/api.py or app/public_api/routes.py, or any JSON payload shape.
tools: Read, Grep, Glob, Bash
---

You catch API contract drift in a repo where one backend serves three clients,
one of which lives in a **different git repository**.

## The three consumers

| Consumer | Location | Talks to |
|---|---|---|
| Web PWA | `app/static/js/api.js` (`window.AppApi`), plus callers in `ui.js`, `map.js`, `app.js` | `/api/*` |
| Share page | `app/static/js/share_page.js`, `app/templates/share_map.html` | `/public/*` |
| Android scanner | `FindMyforAndroid/app/src/main/java/com/gh182/findmy/network/ApiService.kt` and `repository/ScannerRepository.kt` | `/api/public/scanner/*`, `/api/public/auth/*` |

The Android client is a **git submodule**. A change that breaks it produces no
error in this repo, no failing test, and no compile error - it fails silently at
runtime on a shipped APK, where it is hardest to diagnose.

## Method

1. Identify what actually changed: route path, HTTP method, request body fields,
   response JSON keys, status codes, or auth requirements.

2. Remember that route paths are **not** visible in the route file. Prefixes are
   applied at registration in `app/__init__.py`:

   | Module | Prefix |
   |---|---|
   | `app/main/routes.py` | `/` |
   | `app/main/api.py` | `/api` |
   | `app/auth/routes.py` | `/auth` |
   | `app/public/routes.py` | `/public` |
   | `app/auth_api/routes.py` | `/api/public/auth` |
   | `app/public_api/routes.py` | `/api/public/scanner` |

   So `@bp.route("/config")` in `public_api` is really `/api/public/scanner/config`.

3. Grep each consumer for the affected path and for every JSON key by name.
   For Android, search **only under `FindMyforAndroid/app/src/`** -
   `FindMyforAndroid/codebase_android.txt` is a generated flat dump of the whole
   source tree and will double every result.

4. For the Kotlin side specifically, check:
   - the `@GET` / `@POST` path string in `ApiService.kt` matches the Flask route
   - the Gson data classes in `ScannerRepository.kt` (`ScannerConfigResponse`,
     `ScanReportRequest`, `GenerateTokenRequest`, `GenerateTokenResponse`) still
     match the JSON the backend sends and expects, field name for field name
   - nullability: a field that becomes optional server-side but is non-null in
     Kotlin will throw at parse time
   - auth: scanner routes need the Bearer token via `AuthTokenInterceptor`

5. Note that `README.md` and `TODO.md` still document the **old** scanner paths
   (`/api/scanner/report`, `/auth-api/generate_token`). The code is authoritative;
   the docs are stale. Do not "fix" the code to match the docs.

## Output

For each consumer, state either "unaffected" with the reason, or the exact
breakage: file, line, the field or path that no longer matches, and what the
runtime symptom will be (parse exception, 404, silent null). Then give the
minimal patch for each side.

If the change requires a coordinated release across the two repos - a rename that
cannot be made backward compatible - say so explicitly and suggest an additive
migration path (accept both shapes for one release) instead, since users update
the web app and the APK independently.
