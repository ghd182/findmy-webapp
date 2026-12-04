# AGENTS.md

Instructions for AI coding agents working in this repository. Tool-neutral: read
by Google Antigravity, GitHub Copilot, Gemini CLI, and any other agent that
honours the AGENTS.md convention.

Claude Code additionally reads [CLAUDE.md](CLAUDE.md), which contains the same
material in more depth. **If you support only one file, use this one.**

---

## 1. Hard rules — read before writing anything

This repository contains **live secrets and real Find My key material** in the
working tree. These are not hypothetical:

| Path | Contains |
|---|---|
| `.env` | `SECRET_SEED`, `FERNET_SEED`, `VAPID_SEED` |
| `data/app.db` | the live SQLite database |
| `data/<user>/*.keys`, `*.plist` | private keys that locate real physical trackers |
| `data/<user>/apple_credentials.json` | Fernet-encrypted Apple account credentials |
| `FindMyforAndroid/**/google-services.json`, `local.properties` | Firebase and local SDK config |

**Never read, edit, move, delete, or print the contents of any of the above.**
Anyone holding the `.keys`/`.plist` files can follow the owner's belongings.

Consequences that are easy to cause and hard to undo:

- Changing `FERNET_SEED` makes every stored Apple password permanently undecryptable.
- Changing `VAPID_SEED` invalidates every existing push subscription.
- Editing anything in `data/` corrupts real user state; there is no backup in-repo.

If a task genuinely requires one of these files, stop and ask the human to do it.

Two more standing rules:

- **Do not reformat existing code.** There is no formatter and no CI; the codebase
  is not uniformly styled. Match the surrounding file. A reformat buries the real
  change in diff noise.
- **`FindMyforAndroid/` is a git submodule** pointing at `ghd182/findmy-for-android`.
  Changes there are a separate repository and a separate commit.

---

## 2. What this project is

A self-hosted, multi-user alternative to Apple's Find My, in two parts:

1. **Flask web app** (`app/`) — tracks Apple accessories via
   [FindMy.py](https://github.com/malmeloo/FindMy.py), serves a Material 3 PWA
   with a Leaflet map, sends VAPID web push, and is the backend API for (2).
2. **Native Android scanner** (`FindMyforAndroid/`, submodule) — Kotlin, does
   background BLE scanning for owned devices and reports sightings to the API.
   It also embeds the PWA in a WebView, so both share one UI.

Stack: Python 3.11 (Docker runs 3.13-alpine), Flask 3.1, SQLAlchemy 2.0,
Flask-Migrate/Alembic, APScheduler, Flask-Login, Flask-Limiter, Waitress,
SQLite. Frontend is vanilla JS with no build step. Deployment is Docker Compose.

`TODO.md` is the live roadmap and is more accurate than `README.md`.

---

## 3. Commands

The local virtualenv is `.venv/` (Python 3.11). On Windows the interpreter is
`.venv/Scripts/python.exe`.

```bash
python run.py                                    # serve on :5000, starts APScheduler

python -m pip install -r requirements-dev.txt    # pytest + ruff
python -m pytest tests/                          # full suite
python -m pytest tests/test_android_api.py::test_name   # one test
python -m ruff check app/                        # errors only (F, E9) by config

FLASK_APP=run.py python -m flask db upgrade      # apply migrations
FLASK_APP=run.py python -m flask db migrate -m "msg"

docker compose up -d --build                     # the real deployment path
```

Android, from `FindMyforAndroid/` (needs a Firebase `google-services.json` that
is deliberately not committed):

```bash
./gradlew assembleDebug
./gradlew test
```

---

## 4. Architecture you cannot infer from a single file

### Authorization is centralized

`before_request_checks` in `app/__init__.py` is the **single gate for the whole
app**, and it runs *before* any route decorator. Order:

1. path starts with `/api/public/scanner/` → defer to the route's `@token_required`
2. endpoint is in the hardcoded `publicly_accessible_endpoints` set (or path is `/`) → allow with no auth
3. otherwise → require a Flask-Login session, else redirect to login
4. session present, but endpoint not in `creds_optional_session_endpoints` → also require Apple credentials on file

**Adding a route usually means editing one of those two sets.** A new public or
credentials-free endpoint that is not registered there will silently redirect
instead of running. Conversely, adding an endpoint to
`publicly_accessible_endpoints` removes authentication entirely — be sure that
is intended.

### Two authentication systems

| Consumer | Mechanism |
|---|---|
| Browser / PWA | Flask-Login session cookie + CSRF (`X-CSRFToken`, added automatically by `AppApi._fetch`) |
| Android scanner | Bearer token, stored hashed in the `api_token` table, CSRF-exempt by design |

### Blueprint URL prefixes are applied at registration

A route's real path is never visible in its own file:

| Module | Prefix |
|---|---|
| `app/main/routes.py` | `/` |
| `app/main/api.py` | `/api` (the bulk of the web API) |
| `app/auth/routes.py` | `/auth` |
| `app/public/routes.py` | `/public` (share links, PWA assets) |
| `app/auth_api/routes.py` | `/api/public/auth` |
| `app/public_api/routes.py` | `/api/public/scanner` |

So `@bp.route("/config")` in `public_api` is really `/api/public/scanner/config`.
The `/api/public/*` prefixes exist so Cloudflare Access can let the Android app
through. **`README.md` and `TODO.md` still document the old paths
(`/api/scanner/report`, `/auth-api/generate_token`); the code is correct and the
docs are stale.** Do not "fix" the code to match the docs.

### Storage is a DB/file hybrid

`app/models.py` holds users, devices, geofences, tokens, shares, subscriptions
and notification history in SQLite. But `data/<username>/` also holds `.plist` /
`.keys` accessory files, `apple_credentials.json` and `cache.json` on disk.
`app/services/user_data_service.py` (~2200 lines) is the **only** layer that
should touch either side. Ownership is by `user_username` foreign key — a query
that filters on a resource id but not also on the current user is an IDOR.

### Background scheduler

`app/scheduler/tasks.py` registers APScheduler jobs in `create_app`, but the
scheduler is **started in `run.py`** at module scope so it also starts under
Waitress. Jobs are skipped entirely when `TESTING`. Every task wraps itself in
`app.app_context()`. The fetch interval is global, not per user.

### Configuration is derived from seeds

`app/config.py` derives `SECRET_KEY`, the Fernet key and the VAPID keypair from
env seeds at import time. `ProductionConfig` **raises at import** if no
persistent `SECRET_KEY` is derivable, so misconfiguration is a startup crash
rather than a silent insecure fallback.

### Frontend has no build step

`app/static/js/*.js` attach globals (`window.AppApi`, `window.AppState`,
`window.AppUI`, …) and `app/templates/index.html` loads them in a **required
order**: `config → state → utils → api → map → ui → notifications → app →
scanner`. Adding a file means adding a `<script>` tag in the right position.

**Cache busting is manual and lives in two places that must move together:**

- `APP_VERSION` in `app/config.py` — appended as `?v=` to every static URL
- `CACHE_NAME` in `app/static/sw.js` — the service worker cache key

Bump only one and the service worker keeps serving stale assets: the change
appears not to have shipped. Automated by
`python .claude/skills/bump-version/scripts/bump_version.py <version>`.

### The API has three consumers

Any change to a JSON payload in `app/main/api.py` or `app/public_api/routes.py`
affects `app/static/js/api.js`, the share page, **and**
`FindMyforAndroid/app/src/main/java/com/gh182/findmy/network/ApiService.kt` —
the last of which is a different repository and will fail silently at runtime.

---

## 5. Migrations

SQLite has no `ALTER COLUMN` and no `DROP COLUMN`. Alembic emulates them by
rebuilding the table, but **only inside `with op.batch_alter_table(...)`**.
Autogenerated migrations do not know this — fix them by hand.

Current chain: `8843e2c97c02 → 40d3f921e7c6 → 5a8b8bcdeeb1 → a9c8b7d6e5f4`

`entrypoint.sh` runs a raw `sqlite3 UPDATE alembic_version ...` on container
start to force known-bad revision ids to `5a8b8bcdeeb1` before upgrading. Do not
renumber or delete existing revisions: that script's pinned id must keep
existing, or every deployed instance fails to boot. Keep the history linear and
single-headed.

Validate with `python .claude/skills/db-migration/scripts/check_migration.py`.

---

## 6. Other traps

- **`FindMyforAndroid/codebase_android.txt` is a generated flat dump of the whole
  Android source.** Every search across the submodule returns duplicated hits.
  Restrict searches to `FindMyforAndroid/app/src/`.
- **Docker runs Python 3.13-alpine; the local venv is 3.11.9.** Some differences
  only appear in the container.
- **`docker-compose.yml`/`.yaml` and `portainer_docker-compose.*` are duplicated
  pairs**, and `.gitignore` ignores `*.yaml`, so only the `.yml` files are
  tracked. Edit the `.yml` variants.
- **Interactive 2FA is a stateful flow**, not a one-shot login.
  `AppleDataService.perform_account_login` returns a `LoginState` and the
  frontend drives `/api/auth/*` to completion.
- Subsystem background notes live in `.claude/skills/*/SKILL.md` (Flask backend,
  SQLAlchemy, theming, PWA, web push). They are plain Markdown and readable by
  any agent.
