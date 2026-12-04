# TODO / Roadmap

## 🔥 High Priority / Near Term
*   **[Native Scanner & Backend] FCM Integration (Android):** Implement `MyFirebaseMessagingService.sendRegistrationToServer` (ensure it triggers when token changes *and* user is linked). Handle incoming data messages correctly in `onMessageReceived` and display native notifications using `NotificationManager`.
*   **[Native Scanner & Backend] FCM Integration (Backend):** Modify Flask backend: Add DB field/storage for FCM tokens per user/subscription. Update `/api/subscribe` endpoint to robustly handle optional `fcm_token` in payload and store it. Implement FCM sending logic in `NotificationService` using `firebase-admin` or similar library to push alerts to registered Android devices.
*   **[Security] Review & Expand Rate Limiting:** Apply `Flask-Limiter` to *all* sensitive API endpoints (incl. new scanner/FCM endpoints). Review existing limits for appropriate values.
*   **[Feature] Play Sound / Lost Mode (Web & Backend):** Implement backend logic and API endpoints using `FindMy.py` for these actions. Add UI controls in web app.

---

## ▶️ Medium Priority
*   **[Native Scanner] UI Refinement:** Improve `ScannerFragment` UI: Show scan progress/status clearly (beyond ViewModel status text). Enhance `ScanResultAdapter` to display RSSI, relative time, matched device info prettily.
*   **[Native Scanner] Settings Integration:** Expand settings within the Android app (or via JS interface to web settings) to: Display current link status. Potentially allow override scan interval. Display scanner status/last run time/last report time. Improve error display.
*   **[UI/UX] Map Marker Clustering:** Implement `Leaflet.markercluster` for web map performance with many devices/history points.
*   **[Backend] External Error Reporting (Sentry, etc.).**
*   **[Testing] Unit & Integration Tests (Flask & Android).**
*   **[Security] JavascriptInterface Security:** Review and harden `WebAppInterface` methods if more complex data/actions are passed between PWA and Native.

---

## ⬇️ Low Priority
*   [UI/UX] Accessibility (A11y) Review (Web & Android).
*   [UI/UX] PWA Offline Cache Improvements (`sw.js`).
*   [UI/UX] Granular Loading States (Web & Android).
*   [UI/UX] Smooth CSS Transitions (Web).
*   [Refactor] Centralized Task Triggering (Websockets?).
*   [Docs] Improve Documentation (Architecture, Android Setup, FCM, Theme Sync).
*   [Refactor] Code Quality (Linters, Formatters).
*   **[Native Scanner] Advanced Filtering:** Investigate native Android `ScanFilter` capabilities (e.g., `manufacturerDataMask`).
*   **[Native Scanner] Queued Backend Reporting:** Implement offline queue in Android to send reports when connectivity returns.
*   **[Native Scanner] Battery Optimization:** Fine-tune `WorkManager`, scan parameters.

---

## 🧊 Icebox / Future Ideas
*   [Feature] User-to-User Device Sharing.
*   [Feature] Custom Map Tile Layers.
*   [Feature] Battery History Graph.
*   [i18n/l10n] Internationalization.
*   [Demo] Public read-only demo instance.
*   [Native Scanner] iOS Companion App.

## ✅ Recently Implemented / Done
*   **[Done] [Native Scanner] Adaptive Scan Window:** Implemented stateful, adaptive key-matching window in `KeyManager.kt` to reduce computational load. Scan window starts narrow and widens if a device has not been seen recently.
*   **[Done] [Native Scanner] UI Display & Real-time Updates:** Connected `BleScanWorker` progress to `ScannerViewModel` and `RecyclerView`, allowing the UI to update in near real-time as devices are found. The list now uses user-defined names and icons from the backend for a cohesive UX.
*   **[Done] [Native Scanner] Robust Initialization & State:** Fixed crash on startup by implementing a self-healing mechanism for `EncryptedSharedPreferences`. Ensured scanner device list state is persisted across app restarts.
*   **[Done] [Native Scanner] Implement BLE Scanning & Key Matching:** Implemented actual BLE scanning logic in `BleScanWorker.kt` and key generation/matching logic in `KeyManager.kt`.
*   **[Done] [UI/UX] Theme Sync (Native Application & WebApp):** Implemented logic in Android (`MainActivity`) to dynamically apply the user's preferred color (received from web app via `updateNativeThemeColor` interface and stored in SharedPreferences) to the native Material Components theme at runtime using `DynamicColorsOptions`.
*   [Done] UI Navigation Rearrangement (Drawer, Bottom Nav, More Menu)
*   [Done] Multi-User Auth & Registration
*   [Done] Apple Device Tracking (.plist/.keys)
*   [Done] Interactive Map (Leaflet, OSM) & Basic Markers
*   [Done] Location History Trail & Slider (Basic Implementation)
*   [Done] Material 3 Design (Light/Dark, Dynamic Color via JS for Web)
*   [Done] Geofencing (Create, Link - Basic)
*   [Done] Web Push Notifications (VAPID Setup, Basic Sending)
*   [Done] Notification History Page & Management API (Basic CRUD)
*   [Done] Public Device Sharing via Links & Management API/Page
*   [Done] Device Configuration API (Name, Label, Color, Visibility, Icon)
*   [Done] Secure Credential Storage (Fernet/Base64 Fallback)
*   [Done] Configuration Import/Export API & Basic UI
*   [Done] Account Deletion API & Basic UI Flow
*   [Done] PWA Support (Basic Offline Shell via Service Worker)
*   [Done] Seed-Based Key Generation (Flask Secret, Fernet, VAPID) & Prod Validation
*   [Done] Dockerization (ARM64 Optimized) & Anisette Server Integration
*   [Done] CSRF Protection (Flask-WTF)
*   [Done] Background Fetch Scheduling (APScheduler) & Manual Trigger API
*   [Done] Atomic File Saving & Locking (Via `json_utils`)
*   [Done] Dynamic SVG Icon Generation (Backend & Frontend Helper)
*   [Done] Public Asset Serving Consolidation
*   [Done] Basic Interactive 2FA Flow (Backend State, API Endpoints, Frontend JS/HTML)
*   [Done] Basic Rate Limiting (Login/Register)
*   [Done] Backend Database Migration (SQLite)
*   **[Done] [Native Scanner] Backend API:** `/api/scanner/config` endpoint created and now includes rich display data.
*   **[Done] [Native Scanner] Backend API:** `/api/scanner/report` and `/auth-api/generate_token` endpoints created.
*   **[Done] [Native Scanner] Android App Shell:** `MainActivity` with `BottomNavigationView`, `WebViewFragment`, `ScannerFragment`.
*   **[Done] [Native Scanner] Android ViewModel & Auth:** `ScannerViewModel` with LiveData for status, linking logic using `RetrofitClient` and secure `TokenStorage`.
*   **[Done] [Native Scanner] Android Worker:** `BleScanWorker` created and handles background tasks.
*   **[Done] [Native Scanner] Build Config:** Added all necessary dependencies (`security-crypto`, BouncyCastle, etc.).
*   **[Done] [UI/UX] Conditional Web Scanner:** Verified `isRunningInAndroidApp` JS interface hides web scanner tab.
*   **[Partially Done] [Native Scanner] FCM Setup:** Android dependencies, service, manifest entries added; Backend sending & Token storage TODO.
*   **[Partially Done] [Native Scanner] Permissions Flow:** App requests all necessary permissions on startup; a more guided, "as-needed" flow could be implemented later.