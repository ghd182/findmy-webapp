---
applyTo: "FindMyforAndroid/**"
---

# Android scanner (git submodule)

## This is a separate repository

`FindMyforAndroid/` is a git submodule pointing at
`ghd182/findmy-for-android`. Changes here are a separate commit in a separate
repo, and a superproject commit to move the pointer. Do not assume a change here
ships with a change to the Flask app.

## Search only under `app/src/`

`FindMyforAndroid/codebase_android.txt` is a **generated flat dump of the entire
Android source tree**. Every search across the submodule returns duplicated hits
from it. Restrict searches to `FindMyforAndroid/app/src/`.

## The API contract is unenforced

The Kotlin client talks to the Flask backend in the parent repository. Nothing
checks that they agree — no shared schema, no codegen, no integration test. A
mismatch produces no compile error and fails silently at runtime on a shipped
APK.

The contract lives in:

- `app/src/main/java/com/gh182/findmy/network/ApiService.kt` — Retrofit paths
- `app/src/main/java/com/gh182/findmy/repository/ScannerRepository.kt` — the Gson
  data classes `ScannerConfigResponse`, `ScanReportRequest`,
  `GenerateTokenRequest`, `GenerateTokenResponse`

Backend endpoints (note the prefixes are applied at blueprint registration in
`app/__init__.py`, not visible in the route files):

| Kotlin path | Flask source |
|---|---|
| `api/public/scanner/config` | `app/public_api/routes.py` |
| `api/public/scanner/report` | `app/public_api/routes.py` |
| `api/public/auth/generate_token` | `app/auth_api/routes.py` |

`README.md` and `TODO.md` in the parent repo document older paths
(`/api/scanner/report`, `/auth-api/generate_token`). Those docs are stale; the
Kotlin and Flask code agree with each other and are correct.

When changing a data class, check nullability: a field that becomes optional
server-side but stays non-null in Kotlin throws at parse time.

## Auth and storage

- The scanner authenticates with a Bearer token obtained from
  `generate_token`, attached by `AuthTokenInterceptor`, and stored in
  `EncryptedSharedPreferences` via `TokenStorage`.
- `google-services.json` and `local.properties` are deliberately not committed.
  Never read, print, or add them to git.

## Build

```bash
./gradlew assembleDebug
./gradlew test
```

`minSdk` 29, `targetSdk`/`compileSdk` 35, JVM target 11, view binding enabled.
Background scanning uses `WorkManager` (`BleScanWorker`); much of the BLE
scanning and key-matching logic is still unimplemented — see the top of
`TODO.md` before assuming a feature works.
