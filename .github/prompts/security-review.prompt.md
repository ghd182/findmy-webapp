---
mode: agent
description: Audit routes and auth-adjacent code for missing authorization, ownership, rate limiting or CSRF
---

Perform a security review of the current diff (or of the files I name).

This app stores Apple account credentials and the private key material that
locates real people's belongings. An endpoint that leaks another user's device is
a physical-safety issue, not just a data leak.

## Authorization is centralized, not per-route

`before_request_checks` in `app/__init__.py` runs *before* any route decorator
and branches in a fixed order:

1. path starts with `/api/public/scanner/` → defer to `@token_required`
2. endpoint is in the hardcoded `publicly_accessible_endpoints` set (or path is
   `/`) → allow with no auth at all
3. otherwise → require a Flask-Login session
4. session present but endpoint not in `creds_optional_session_endpoints` → also
   require Apple credentials on file

A route's real protection is therefore decided by two hardcoded sets **in a
different file**. Read them before judging any route: a route with no
`@login_required` is usually still protected, and claiming otherwise is a false
positive.

## Check, in priority order

1. **Unauthenticated exposure** — anything newly added to
   `publicly_accessible_endpoints`. Does it return user data?
2. **IDOR** — any lookup of a `Device`, `Geofence`, `NotificationHistory`,
   `PushSubscription`, `ApiToken` or share that filters on a resource id but not
   also on the current user. Ownership is the `user_username` foreign key.
3. **Missing rate limits** on sensitive endpoints (login, registration, token
   generation, 2FA, share creation, scanner endpoints). This is the top open
   security item in `TODO.md`.
4. **CSRF gaps** — state-changing session routes must not be exempt. Only the
   token-authenticated scanner routes have a legitimate reason.
5. **Share links** (`app/public/routes.py`) — expiry enforcement, revocation,
   unguessable ids, and whether one share can be pivoted into another device.
6. **Secret handling** — Fernet-encrypted passwords, seed derivation in
   `app/config.py`, and the `ENCRYPTION_ENABLED` fallback that silently stores
   base64 instead of ciphertext when `FERNET_KEY` is missing. Flag anything that
   logs, returns, or serializes a credential, token, seed, or key material.
7. **Key file uploads** — path traversal in filenames, storage location, and
   whether one user can read another's.

## Rules

- Never read anything under `data/`, `.env`, `*.keys`, `*.plist`, or
  `google-services.json`. Reason about the code that touches them instead.
- Verify before reporting: trace the actual request path through
  `before_request_checks` and the route body.
- Report only what you can point at — file, line, the concrete request an
  attacker would send, and what they would get back. No generic hardening advice.
- Rank by exploitability against a real deployment. If you find nothing, say so
  plainly rather than padding.
