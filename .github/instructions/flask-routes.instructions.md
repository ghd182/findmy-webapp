---
applyTo: "app/**/routes.py,app/main/api.py,app/__init__.py"
---

# Flask routes and blueprints

## Authorization happens elsewhere

Do not judge a route's protection by its own decorators. `before_request_checks`
in `app/__init__.py` gates every request *before* any decorator runs:

1. path starts with `/api/public/scanner/` → defer to `@token_required`
2. endpoint in `publicly_accessible_endpoints` (or path `/`) → **no auth at all**
3. otherwise → Flask-Login session required
4. session present, endpoint not in `creds_optional_session_endpoints` → Apple
   credentials also required, else redirect to the credentials page

When adding a route, decide which of those buckets it belongs in and edit the
corresponding set in `app/__init__.py`. Symptoms of getting this wrong:

- forgot to add a public endpoint → it silently 302s to `/auth/login`
- forgot `creds_optional_session_endpoints` → it 302s to the credentials page
  even for a logged-in user (this is why several `/api/android/*` tests currently
  fail with 302 instead of 200)
- added to `publicly_accessible_endpoints` by mistake → the endpoint is exposed
  to the internet with no authentication

## Real URLs

Prefixes come from `app.register_blueprint(...)` in `app/__init__.py`, not from
the route file:

| Module | Prefix |
|---|---|
| `app/main/routes.py` | `/` |
| `app/main/api.py` | `/api` |
| `app/auth/routes.py` | `/auth` |
| `app/public/routes.py` | `/public` |
| `app/auth_api/routes.py` | `/api/public/auth` |
| `app/public_api/routes.py` | `/api/public/scanner` |

The `/api/public/*` prefixes exist so Cloudflare Access can let the Android app
through. Keep them.

## Rules for new endpoints

- **Scope every query to the current user.** `current_user.id` for session
  routes, `get_current_api_user()` for token routes. Ownership is the
  `user_username` foreign key. A lookup by resource id alone is an IDOR that
  exposes another user's device locations.
- **Rate-limit anything sensitive** with `@limiter.limit(...)`: auth, token
  generation, 2FA, share creation, scanner endpoints. This is the top open
  security item in `TODO.md`.
- **Do not add `@csrf.exempt` to session routes.** Only the token-authenticated
  scanner routes have a legitimate reason to be exempt.
- **Persistence goes through `UserDataService`**, not direct `db.session` calls
  scattered in routes.
- **API errors return JSON.** The 404/500/400 handlers in `app/__init__.py`
  branch on `request.blueprint in ("api", "public_api", "auth_api")`; a new API
  blueprint must be added there or it will return an HTML error page to a JSON
  client.
- Any change to a response shape breaks up to three clients — see
  `.github/prompts/api-contract-check.prompt.md`.
