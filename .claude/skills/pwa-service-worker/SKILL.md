---
name: pwa-service-worker
description: Background on this project's PWA setup - the manifest, install behaviour, and the hand-written service worker in app/static/sw.js. Load when changing offline caching, sw.js, or the manifest.
user-invocable: false
---

# Knowledge Base: Progressive Web App (PWA)

## What is a PWA?

A **Progressive Web App (PWA)** is a type of application software delivered through the web, built using common web technologies including HTML, CSS, and JavaScript. It is intended to work on any platform that uses a standards-compliant browser.

PWAs are essentially web applications that have been enhanced with modern web APIs to provide a more native app-like experience.

### Key Features

1.  **Installable**: Users can "install" the web app to their home screen, making it easily accessible just like a native app.
2.  **App-like Feel**: It can be launched in its own standalone window, without the browser's address bar and UI, providing a more immersive experience.
3.  **Offline Capable**: Through the use of a **Service Worker**, a PWA can cache application assets (HTML, CSS, JS, images) and data. This allows it to load instantly on subsequent visits and even work offline or on low-quality networks.
4.  **Engaging**: Can receive **Push Notifications** (even when the app is not open), keeping users engaged.

### Core Technology

- **Web App Manifest**: A JSON file (`manifest.json` or `manifest.webmanifest`) that tells the browser about your web application and how it should behave when 'installed' on the user's mobile device or desktop. It includes information like the app's name, icons, start URL, and display mode (e.g., `standalone`).
- **Service Worker**: A script that your browser runs in the background, separate from a web page, opening the door to features that don't need a web page or user interaction. It's the cornerstone of features like offline support and push notifications.

## How is it used in this App?

The `findmy-multiuser` web application is configured as a PWA. This provides several benefits:

- **Installable**: Users can add the web app to their phone's home screen, allowing them to launch it quickly like any other app.
- **Immersive Experience**: When launched from the home screen, it opens in a standalone window, hiding the browser's navigation bar. This is especially important for the Android app, which embeds the PWA in a `WebView` to create a seamless, native-like interface.
- **Foundation for Notifications**: Having a PWA structure with a service worker is a prerequisite for implementing Web Push notifications, which this app uses for alerts.

The presence of a `manifest.json` file and a service worker registration script in the frontend code are the key indicators of its PWA capabilities. The Android app leverages this by wrapping the installed PWA, providing a hybrid approach that combines the best of web and native technologies.