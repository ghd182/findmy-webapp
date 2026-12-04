# GitHub Copilot instructions

Repository-wide context for Copilot Chat, Copilot coding agent, and Copilot code
review. Full detail is in [AGENTS.md](../AGENTS.md); the essentials are inline
here because Copilot does not follow pointers reliably.

## Never touch these

This repository contains **live secrets and real Find My key material** in the
working tree:

- `.env` — `SECRET_SEED`, `FERNET_SEED`, `VAPID_SEED`
- `data/app.db` — the live SQLite database
- `data/<user>/*.keys`, `*.plist` — private keys that locate real physical trackers
- `data/<user>/apple_credentials.json` — encrypted Apple account credentials
- `FindMyforAndroid/**/google-services.json`, `local.properties`

Do not read, edit, move, delete, or print any of them. Anyone holding the
`.keys`/`.plist` files can follow the owner's belongings. Changing `FERNET_SEED`
permanently destroys every stored Apple password; changing `VAPID_SEED`
invalidates every push subscription; editing `data/` corrupts real user state
with no in-repo backup.

## Project shape

A self-hosted, multi-user alternative to Apple's Find My:

1. **Flask web app** (`app/`) — tracks Apple accessories via FindMy.py, serves a
   Material 3 PWA with a Leaflet map, sends VAPID web push, and is the backend
   API for (2).
2. **Native Android scanner** (`FindMyforAndroid/`, a **git submodule** pointing
   at `ghd182/findmy-for-android`) — Kotlin, background BLE scanning, reports
   sightings to the API, and embeds the PWA in a WebView.

Python 3.11 locally (Docker runs 3.13-alpine), Flask 3.1, SQLAlchemy 2.0,
Flask-Migrate/Alembic, APScheduler, Flask-Login, Flask-Limiter, Waitress,
SQLite. The frontend is vanilla JS with **no build step**. Deployment is Docker
Compose. `TODO.md` is the live roadmap and is more accurate than `README.md`.

## Commands

```bash
python run.py                                  # serve on :5000, starts APScheduler
python -m pip install -r requirements-dev.txt  # pytest + ruff
python -m pytest tests/                        # test suite
python -m ruff check app/                      # errors only, per pyproject.toml
FLASK_APP=run.py python -m flask db upgrade    # migrations
docker compose up -d --build                   # the real deployment path
```

## Five things that are easy to get wrong

### 1. Authorization is centralized, not per-route

`before_request_checks` in `app/__init__.py` gates the **entire app** and runs
*before* any route decorator:

1. path starts with `/api/public/scanner/` → defer to `@token_required`
2. endpoint is in the hardcoded `publicly_accessible_endpoints` set (or path is
   `/`) → allow with no auth at all
3. otherwise → require a Flask-Login session
4. session present but endpoint not in `creds_optional_session_endpoints` → also
   require Apple credentials on file

Adding a route usually means editing one of those two sets. A new endpoint not
registered there **silently redirects instead of running**. Adding one to
`publicly_accessible_endpoints` removes authentication entirely.

### 2. URL prefixes are applied at registration

A route's real path is never visible in its own file:

| Module | Prefix |
|---|---|
| `app/main/routes.py` | `/` |
| `app/main/api.py` | `/api` |
| `app/auth/routes.py` | `/auth` |
| `app/public/routes.py` | `/public` |
| `app/auth_api/routes.py` | `/api/public/auth` |
| `app/public_api/routes.py` | `/api/public/scanner` |

`README.md` and `TODO.md` document the **old** scanner paths
(`/api/scanner/report`, `/auth-api/generate_token`). The code is correct; the
docs are stale. Do not change code to match the docs.

### 3. The cache-busting pair

`APP_VERSION` in `app/config.py` and `CACHE_NAME` in `app/static/sw.js` must be
bumped **together**, or the service worker keeps serving stale assets and the
change appears not to have shipped.

### 4. SQLite migrations need batch mode

SQLite has no `ALTER COLUMN` or `DROP COLUMN`. Wrap every one in
`with op.batch_alter_table(...)`. Keep history linear and single-headed, and
never renumber an existing revision — `entrypoint.sh` pins one by id and every
deployment fails to boot if it disappears.

### 5. Three consumers of one API

A JSON change in `app/main/api.py` or `app/public_api/routes.py` affects
`app/static/js/api.js`, the share page, **and**
`FindMyforAndroid/app/src/main/java/com/gh182/findmy/network/ApiService.kt` —
which is a different repository and fails silently at runtime.

## Style

- **Do not reformat existing code.** No formatter, no CI, not uniformly styled.
  Match the surrounding file.
- Ownership is by `user_username` foreign key — a query filtered on a resource id
  but not also on the current user is an IDOR.
- `app/services/user_data_service.py` is the only layer that should touch
  persistence (it spans both the DB and per-user files on disk).
- When searching the Android submodule, restrict to `FindMyforAndroid/app/src/`.
  `FindMyforAndroid/codebase_android.txt` is a generated flat dump that doubles
  every search result.
