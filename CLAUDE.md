# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A self-hosted, multi-user alternative to Apple's Find My, made of two deliverables in one repo:

1. **Flask web app** (`app/`) — tracks Apple accessories via [FindMy.py](https://github.com/malmeloo/FindMy.py), serves a Material 3 PWA with a Leaflet map, sends web push, and acts as the backend API for (2).
2. **Native Android scanner** (`FindMyforAndroid/`) — a **git submodule** (`ghd182/findmy-for-android`), Kotlin/Gradle. Does background BLE scanning for owned devices and reports sightings back to the Flask API. It also embeds the PWA in a WebView, so the two share one UI.

`TODO.md` is the live roadmap and is more accurate than `README.md`.

## Commands

The local venv is at `.venv/` (Python 3.11). On Windows use `.venv/Scripts/python.exe`; there is no console-script shim assumption in this repo, so prefer `python -m`.

```bash
# Run locally (starts Waitress + the APScheduler background jobs)
.venv/Scripts/python.exe run.py            # http://localhost:5000

# Database migrations (FLASK_APP is run.py)
FLASK_APP=run.py .venv/Scripts/python.exe -m flask db upgrade
FLASK_APP=run.py .venv/Scripts/python.exe -m flask db migrate -m "message"

# Tests — pytest is NOT in requirements.txt and is not installed in .venv.
.venv/Scripts/python.exe -m pip install pytest
.venv/Scripts/python.exe -m pytest tests/
.venv/Scripts/python.exe -m pytest tests/test_android_api.py::test_name   # single test

# Syntax check after edits (there is no linter/formatter configured)
.venv/Scripts/python.exe -m py_compile app/path/to/file.py

# Docker (the intended deployment path; runs migrations via entrypoint.sh)
docker compose up -d --build
```

Android (from `FindMyforAndroid/`, requires a `google-services.json` in `app/` that is deliberately gitignored):

```bash
./gradlew assembleDebug
./gradlew test
```

## Architecture

### Request gating is centralized, not per-route

`before_request_checks` in [app/\_\_init\_\_.py](app/__init__.py) is the single authorization gate for the entire app, and it runs **before** any route decorator. It branches in a fixed order:

1. Path starts with `/api/public/scanner/` → defer to the route's `@token_required` (Bearer token auth).
2. Endpoint is in the hardcoded `publicly_accessible_endpoints` set (or path is `/`) → allow.
3. Otherwise → require a Flask-Login session, else redirect to login.
4. Session user, but endpoint not in `creds_optional_session_endpoints` → require Apple credentials on file, else redirect to the credentials page.

**Adding a new route usually means editing one of those two sets in `__init__.py`.** A new public or credentials-free endpoint that isn't registered there will silently redirect instead of running.

### Two auth systems

| Consumer | Mechanism | Where |
|---|---|---|
| Browser / PWA | Flask-Login session cookie + CSRF (`X-CSRFToken`, injected by `AppApi._fetch`) | `app/auth/`, `app/main/` |
| Android scanner | Bearer API token, hashed in the `api_token` table, CSRF-exempt | `app/auth_api/`, `app/public_api/`, `app/utils/auth_utils.py` |

### Blueprint → URL prefix map

Prefixes are set at registration in `create_app`, so a route's real path is never visible from its own file:

| Module | Prefix |
|---|---|
| `app/main/routes.py` | `/` |
| `app/main/api.py` | `/api` (the bulk of the web API, ~37 routes) |
| `app/auth/routes.py` | `/auth` |
| `app/public/routes.py` | `/public` (share links, PWA assets) |
| `app/auth_api/routes.py` | `/api/public/auth` |
| `app/public_api/routes.py` | `/api/public/scanner` |

The `/api/public/*` prefixes exist so Cloudflare Access can be configured to let the Android app through. **`README.md` and `TODO.md` still document the old paths (`/api/scanner/report`, `/auth-api/generate_token`) — the code and the Android `ApiService.kt` are correct; the docs are stale.**

### Storage is a DB/file hybrid

`app/models.py` holds users, devices, geofences, tokens, shares, push subscriptions, and notification history in SQLite (`data/app.db`). But `data/<username>/` also holds, on disk:

- `.plist` / `.keys` accessory files — the private key material that makes tracking work
- `apple_credentials.json`, `cache.json`

`UserDataService` ([app/services/user_data_service.py](app/services/user_data_service.py), ~2200 lines) is the only thing that should touch either side. It still contains file→DB merge paths (`_merge_file_devices_to_db`) and `app/utils/migration_utils.py` runs a JSON→DB data migration at startup; both are legacy-compat code, not the primary path. Writes go through `app/utils/json_utils.py` for atomic save + locking.

### Service layer

- `UserDataService` — all persistence, per-user directories, shares, notification state
- `AppleDataService` — FindMy.py login (SRP + Anisette, interactive 2FA state machine) and location fetching
- `NotificationService` — geofence enter/exit, low battery, "not seen" evaluation, cooldowns, web push via pywebpush

### Background scheduler

`app/scheduler/tasks.py` registers APScheduler jobs in `create_app`, but the scheduler is **started in `run.py`**, deliberately at module scope so it starts under Waitress too. Jobs are skipped entirely when `TESTING`. Every task wraps itself in `app.app_context()` — the app object is passed in, not the config, for exactly this reason. The fetch interval is global (`FETCH_INTERVAL_MINUTES`), not per user.

### Configuration by seed

`app/config.py` derives `SECRET_KEY`, the Fernet encryption key, and the VAPID keypair from `SECRET_SEED` / `FERNET_SEED` / `VAPID_SEED` env vars at import time. Consequences:

- Changing `FERNET_SEED` makes every stored Apple password undecryptable.
- Changing `VAPID_SEED` invalidates all existing push subscriptions.
- `ProductionConfig` **raises at import** if no persistent `SECRET_KEY` is derivable, so misconfiguration is a startup crash, not a silent fallback.
- `FLASK_ENV` selects the config class (`production` is the default, including for unknown values).

### Frontend

No build step, no bundler, no ES modules for app code. `app/static/js/*.js` attach globals (`window.AppApi`, `window.AppState`, `window.AppUI`, …) and [index.html](app/templates/index.html) loads them in a **required order**: `config → state → utils → api → map → ui → notifications → app → scanner`. Adding a file means adding a `<script>` tag in the right position.

Cache busting is manual and lives in two places that must move together:

- `APP_VERSION` in [app/config.py](app/config.py) — appended as `?v=` to every static URL
- `CACHE_NAME` in [app/static/sw.js](app/static/sw.js) — the service worker cache key

Bumping only one produces the "my fix isn't showing up" bug, since the service worker keeps serving the old assets.

### Web ↔ Android integration

`isRunningInAndroidApp` (a JS bridge check) hides the web Bluetooth scanner tab inside the wrapper. The web settings push the user's accent color across the bridge; `MainActivity` stores it and re-applies it via Material You `DynamicColorsOptions` on recreate. Any change to the API shape in `app/main/api.py` or `app/public_api/routes.py` has three consumers: `app/static/js/api.js`, the share page, and `FindMyforAndroid/app/src/main/java/com/gh182/findmy/network/ApiService.kt` — the last one lives in a different repo and will fail silently.

## Gotchas

- **Migration history is patched at container start.** [entrypoint.sh](entrypoint.sh) runs raw `sqlite3 UPDATE alembic_version ...` to rewrite known-bad revision ids to `5a8b8bcdeeb1` before `flask db upgrade`. The chain is `8843e2c97c02 → 40d3f921e7c6 → 5a8b8bcdeeb1 → a9c8b7d6e5f4`. If you add a migration, don't renumber existing revisions, and keep using `batch_alter_table` — SQLite cannot `ALTER COLUMN`, and every existing migration relies on batch mode.
- **`data/` contains real user data** on this machine (`app.db`, per-user Apple credentials, `.keys`/`.plist` key material). Anyone holding those key files can locate the owner's trackers. Never read, move, or rewrite anything under `data/`, and never edit `.env` — it holds live seeds.
- **`FindMyforAndroid/codebase_android.txt` is a generated flat dump of the entire Android source.** Every grep across the submodule returns duplicated hits from it. Restrict searches to `FindMyforAndroid/app/src/` when looking for real Kotlin code.
- **Docker runs Python 3.13-alpine; the local venv is 3.11.9.** Behavior differences (and C-extension builds for `cryptography`) show up only in the container.
- **`docker-compose.yml` / `.yaml` and `portainer_docker-compose.*` are duplicated pairs**, and `.gitignore` ignores `*.yaml`, so only the `.yml` files are tracked. Edit the `.yml` variants.
- **No linter, formatter, CI, or pyproject.toml exists.** `py_compile` is currently the only automatic check; the codebase is not consistently formatted, so match the surrounding file rather than reformatting.
- **Interactive 2FA is a stateful flow**, not a one-shot login: `AppleDataService.perform_account_login` returns a `LoginState`, and the frontend drives `/api/auth/*` endpoints to complete it. A background fetch that hits an expired session sets a "re-authentication required" message rather than retrying.
- Subsystem notes live as skills in `.claude/skills/` (`flask-backend`, `database-sqlalchemy`, `pwa-service-worker`, `web-push-notifications`, `frontend-theming`), mirrored for Codex in `.agents/skills/`.
