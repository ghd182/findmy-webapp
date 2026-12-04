# Review style guide

Used by Gemini Code Assist when reviewing pull requests in this repository.
Full architectural context is in [AGENTS.md](../AGENTS.md).

## What this project is

A self-hosted, multi-user Find My alternative: a Flask backend + PWA, and a
Kotlin Android BLE scanner in the `FindMyforAndroid/` submodule. It stores Apple
account credentials and the private key material that locates real physical
trackers, so security defects here have physical-safety consequences.

## Review priorities, highest first

### 1. Authorization and ownership

Authorization is **centralized**, not per-route: `before_request_checks` in
`app/__init__.py` gates the whole app before any route decorator, using two
hardcoded endpoint sets (`publicly_accessible_endpoints`,
`creds_optional_session_endpoints`).

Flag when a PR:

- adds an endpoint to `publicly_accessible_endpoints` — that removes
  authentication entirely; is that intended, and does the endpoint return user data?
- queries `Device`, `Geofence`, `NotificationHistory`, `PushSubscription`,
  `ApiToken` or a share **by id alone**, without also filtering on the current
  user. Nearly every model carries a `user_username` foreign key; omitting it is
  an IDOR that exposes another user's device locations.
- adds a state-changing session route that is CSRF-exempt. Only the
  token-authenticated `/api/public/scanner/*` routes have a legitimate reason.
- adds a sensitive endpoint (auth, token generation, 2FA, share creation)
  without a `Flask-Limiter` limit. `TODO.md` lists this as the top open security item.
- logs, returns, or serializes a credential, an API token, a seed, or key material.

### 2. Migration safety

The database is SQLite. Flag any `op.alter_column`, `op.drop_column`,
`op.drop_constraint` or `op.create_foreign_key` that is **not** inside
`with op.batch_alter_table(...)` — SQLite cannot do these in place.

Also flag: a renumbered or deleted existing revision (`entrypoint.sh` pins a
revision id and every deployment fails to boot if it disappears), a forked
history with more than one head, and a `downgrade()` left as `pass`.

### 3. Cross-repo API contract

Any change to a JSON payload in `app/main/api.py` or `app/public_api/routes.py`
has three consumers: `app/static/js/api.js`, the share page, and
`FindMyforAndroid/app/src/main/java/com/gh182/findmy/network/ApiService.kt`.
The Android client is a **separate repository** — a breaking change there
produces no compile error here and fails silently on a shipped APK. Flag renamed
or removed response fields and ask for an additive migration path.

### 4. Cache-busting pair

`APP_VERSION` in `app/config.py` and `CACHE_NAME` in `app/static/sw.js` must
change together. Flag a PR that ships a frontend asset change with neither, or
that bumps only one.

### 5. Frontend load order

`app/static/js/*.js` attach globals and are loaded in a required order from
`app/templates/index.html`: `config → state → utils → api → map → ui →
notifications → app → scanner`. There is no bundler. Flag a new JS file that is
not added to that list, or added in the wrong position.

## What NOT to comment on

- **Formatting, line length, quote style, import order.** This codebase predates
  any formatter, `ruff` is configured for errors only, and a reformat buries the
  real change in diff noise.
- **Unused locals and unused imports** (`F841`, `F401`). ~50 pre-existing
  instances are deliberately silenced in `pyproject.toml`.
- Type annotations on existing untyped functions, unless the PR is itself a
  typing change.
- Docstrings on small private helpers.
- Suggestions to add CI, switch database, or adopt a frontend framework. Those
  are roadmap decisions tracked in `TODO.md`, not review feedback.
