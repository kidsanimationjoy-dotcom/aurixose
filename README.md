# AURIXOSE

A Windows desktop survey-monitoring and earnings tracker with a dedicated Microsoft Edge workspace.

## Desktop v1.7.0 — Native desktop Arrow pointer

The original dashboard and navigation are preserved. Browser Automation includes the Arrow Agent for visible page analysis, local factual profile matching, and user-triggered desktop pointer movement.

### Arrow Agent
- Analyses visible form fields and uses surrounding question text, labels, placeholders and field names.
- Matches factual fields against details explicitly saved in the user's local profile.
- Optional local Ollama semantic matching (default model: qwen2.5:3b) can interpret unfamiliar wording. It runs on loopback only; no profile values are sent to the model and no cloud API key is needed.
- If Ollama is unavailable, the deterministic classifier remains available.
- On Windows, when you confirm factual profile filling, Arrow moves the real Windows mouse pointer to each matching field before filling it. It does not click buttons or hide the normal pointer. There is one Windows system pointer, not a second independent hardware cursor.
- Unknown questions, opinions, free-text, consent and verification remain for the user. AURIXOSE never invents answers or submits forms automatically.
- The 30-site directory can open up to 30 tabs; actual availability, age and country rules depend on each provider.

### Other retained desktop features
- Existing dashboard, site directory, earnings and multi-currency tools.
- VPN expiry manager, Security Center, activity, reports, backup and settings.
- Dedicated Microsoft Edge workspace and visible in-page Arrow pointer.

### Not included in this release
- Android app with feature parity.
- A universal AI that can safely answer every survey question.
- Automatic survey submission or bypassing eligibility, CAPTCHA, verification or provider rules.

### Safety and compatibility
- Microsoft Edge is required. You sign in yourself.
- Check every provider's minimum age, country availability and assisted-use rules before participating. Never enter an inaccurate age or bypass eligibility.
- Review all suggested values. Submit manually only if the provider permits assisted form filling.
- CAPTCHA, verification and consent decisions remain with you.
- The Windows executable is unsigned; SmartScreen may show a warning. Do not disable Windows security.

### Optional local AI setup
1. Install Ollama on your own computer and download a model such as qwen2.5:3b.
2. Start the local Ollama service.
3. Launch AURIXOSE. The Arrow checks only the local Ollama address at 127.0.0.1:11434.
4. If the model is unavailable, Arrow automatically uses its built-in classifier.

No Ollama setup is required for basic factual matching.


## Android companion project

A native Android companion project is available under `android/`. It includes local encrypted records, the 30-site directory, a lazy-loaded 30-entry tab manager, HTTPS-only WebView safeguards, factual profile matching, earnings, VPN expiry records, activity and backup/restore.

Build instructions: see [android/README.md](android/README.md). A debug APK is built by [the Android workflow](.github/workflows/build-android.yml).

Android currently uses its own local rules-based Arrow classifier; it does not yet share the optional desktop Ollama model or live Windows pointer. Desktop and Android records are stored separately and are not synced. Both platforms require manual review and manual survey submission.


## AURIXOSE v1.9.0 — local Arrow AI and independent software cursor

The v1.9 upgrade adds an independently controlled software cursor inside the Edge/WebView page on Windows and Android. It can move between visible fields and focus the highlighted field without moving the physical system mouse.

Android adds an optional LiteRT-LM model download that runs locally after installation. Its analysis prompt contains question context, choice labels and approved profile key names only. The app retrieves saved factual values locally after a key match. Windows retains its optional loopback-only Ollama/Qwen integration. The platforms now share the same factual-only result policy and review flow, but their models differ in size and capability.

**Limits:** No system-wide second hardware mouse is created. No model can guarantee understanding every question. Uncertain, subjective, consent, verification and eligibility questions remain user-controlled. AURIXOSE does not bypass provider rules or automatically start or submit surveys. Users must check age and location requirements and manually submit only where the provider permits assistance.
