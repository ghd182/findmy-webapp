---
name: frontend-theming
description: Background on Material 3 dynamic theming in this project - the Material Color Utilities seed-colour pipeline in the web app and how the accent colour is mirrored into the native Android theme. Load when changing CSS, theme colours, or the JS theming bridge.
user-invocable: false
---

# Knowledge Base: Material 3 Design & Dynamic Theming

## What is Material 3 and Dynamic Theming?

**Material 3 (M3)** is the latest version of Google's design system, Material Design. It emphasizes personalization, accessibility, and modern aesthetics with features like dynamic color.

**Dynamic Theming** is a key feature of M3. Instead of using a fixed set of colors (e.g., a static primary blue), the entire UI color scheme is algorithmically generated from a single "source" or "seed" color. This creates a harmonious and personalized user experience.

Google's **Material Color Utilities** is a library (available for JavaScript, Java, etc.) that implements the algorithms to generate a full color palette (primary, secondary, tertiary, surface, on-surface, etc.) from a seed color.

## How is it used in this App?

This application implements dynamic theming across both the web frontend and the native Android app for a cohesive look and feel.

### Web Frontend (JavaScript)

1.  **User Selection**: In the web app's settings, the user can pick an accent color.
2.  **Color Generation**: When the user selects a color, a JavaScript function uses the `material-color-utilities` library to generate a full M3 color palette (light and dark schemes).
3.  **CSS Variables**: The generated colors are then applied to the `document.documentElement` as CSS variables.

    ```javascript
    // Simplified example of applying generated theme colors
    import { themeFromSourceColor, applyTheme } from "@material/material-color-utilities";

    function updateUserTheme(seedColor) {
        const theme = themeFromSourceColor(seedColor);

        // The applyTheme function from the library can do this,
        // or it can be done manually.
        const systemDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
        applyTheme(theme, {target: document.body, dark: systemDark});

        // Or manually:
        // document.documentElement.style.setProperty('--md-sys-color-primary', theme.schemes.light.primary);
        // ... and so on for all other color roles.
    }
    ```
4.  **CSS Styling**: The application's main stylesheet uses these CSS variables to style all components (buttons, cards, headers, etc.), ensuring the entire UI reflects the user's chosen color.

### Android Native UI

The `README.md` highlights a particularly neat integration: the native Android components also adopt the user's selected web theme.

1.  **JavaScript Bridge**: When the web app is running inside the Android `WebView`, it uses a JavaScript Interface to pass the user-selected seed color to the native Kotlin/Java code in the `MainActivity`.
2.  **Storing the Color**: The `MainActivity` receives this color and saves it to `SharedPreferences`.
3.  **Applying Dynamic Colors**: On app startup (or when the activity is recreated after a theme change), the `MainActivity` reads the stored color. It then uses Android's `DynamicColorsOptions.Builder()` to set this color as the "content-based" source for the app's Material 3 theme.
4.  **Consistent UI**: Android's Material Components (like the `BottomNavigationView`, `MaterialSwitch`, etc.) automatically pick up the colors generated from this seed, making the native UI elements perfectly match the web content's theme.