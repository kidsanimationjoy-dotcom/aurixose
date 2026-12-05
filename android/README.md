# AURIXOSE Android Companion v1.9.0

The Android app includes the AURIXOSE local-first survey workspace, factual Arrow assistance and a browser-contained software cursor.

## Build
- Android Studio with JDK 17, Android SDK 35 and Gradle 8.7.
- Open the `android/` folder as a Gradle project.
- Run `gradle :app:testDebugUnitTest :app:assembleDebug`.
- APK output: `app/build/outputs/apk/debug/app-debug.apk`.

## Arrow capabilities
- Built-in rules-based factual matching always works without downloading a model.
- Optional SmolLM2-135M LiteRT-LM model can be downloaded over HTTPS into private app storage and run on-device.
- The model receives question/context/choice text and approved profile key names only; saved profile values are read locally by the app after the model proposes an exact key.
- Each page analysis uses a new model conversation, so previous page context is not carried forward.
- The software Arrow cursor is a separate DOM overlay with its own next/previous/focus controls. It does not move the Android system pointer, click, type or submit.
- Uncertain questions, opinions, consent, verification and eligibility remain user-controlled.

## Other features
- Dashboard and 30-entry site directory with up to 30 saved tab records; page loading is lazy to limit memory.
- HTTPS-only navigation, Safe Browsing where available, no mixed content, disabled file/content access.
- Encrypted local JSON state using an Android Keystore-backed AES-GCM key.
- Manual earnings records, manual USD/NGN rate, VPN expiry records, activity, JSON backup/restore and CSV export.

## Platform differences
- Android uses a compact 135M on-device model; Windows uses the optional local Ollama/Qwen model. The policy, prompt schema and factual-only output handling align, but the models are not equal in size or capability.
- Desktop and Android records do not sync; each device stores its own data.
- The Android app's model requires extra download space and memory. Model download is optional.
- VPN records are reminders, not a VPN service. Security Center describes WebView safeguards, not a system-wide firewall.

## Survey and privacy limits
AURIXOSE does not invent respondent information, bypass age/country eligibility, solve CAPTCHAs, evade identity checks or submit surveys automatically. Check each provider's age and location requirements. Start surveys, review every suggestion and submit manually only where the provider permits assistance.
