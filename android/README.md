# AURIXOSE Android Companion

The Android project contains the AURIXOSE survey workspace and local record manager.

## Build
- Android Studio with JDK 17, Android SDK 35 and Gradle 8.7.
- Open the `android/` folder as a Gradle project.
- Run `gradle :app:testDebugUnitTest :app:assembleDebug`.
- APK output: `app/build/outputs/apk/debug/app-debug.apk`.

## Included
- Dashboard and 30-entry site directory with a maximum of 30 saved links.
- One active WebView at a time to limit device memory use.
- HTTPS-only navigation, Safe Browsing where available, no mixed content, and disabled file/content access.
- Arrow factual matching against saved local profile values. Nearby form context is checked before a suggestion is shown.
- User confirmation before factual form filling. There is no automatic submit action.
- Encrypted local JSON state using an Android Keystore-backed AES-GCM key.
- Manual earnings records, manual USD/NGN rate, VPN expiry records, activity, JSON backup/restore and CSV export.

## Limits
- Arrow's Android classifier is local and rule-based. It does not yet run the optional desktop Ollama model on Android.
- Desktop and Android data do not sync; records stay on each device.
- VPN records are reminders, not a VPN service. Security Center describes WebView safeguards, not a system-wide firewall.
- AURIXOSE does not bypass age/country eligibility, CAPTCHA, verification or provider rules, and does not submit surveys automatically.
