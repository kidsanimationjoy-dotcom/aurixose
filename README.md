# AURIXOSE

A Windows desktop survey-monitoring and earnings tracker with a dedicated Microsoft Edge workspace.

## Desktop v1.4.0

**v1.4 upgrades the original v1.3 interface in place.** It retains the original dashboard, navigation, 30-site directory, earnings and multi-currency tools, VPN expiry manager, Security Center, activity, reports, backup and settings. The only existing screen with new controls is Browser Automation.

### v1.4 additions
- Purple arrow-shaped pointer overlay in the dedicated Edge session. The normal Windows mouse cursor remains unchanged.
- Start and pause controls for a sequential survey queue in the existing Browser Automation screen.
- Survey-link discovery across open tabs, with deduplication and review of candidate pages.
- Exact-match profile assistance for factual fields only, using details entered by the user.
- Provider-specific opt-in submission safeguards. CAPTCHA, verification, consent, subjective questions and unanswered fields require human review.

### Safety and compatibility
- Microsoft Edge must be installed. You sign in to websites yourself.
- Survey eligibility and minimum-age rules vary by provider and country. The directory does not guarantee availability or eligibility.
- The app does not invent answers, impersonate users, bypass age or eligibility rules, or evade CAPTCHA and verification.
- Automatic submission is off unless you explicitly enable a provider domain and that provider permits automation.
- The Windows build is unsigned; SmartScreen may display a warning. Do not disable Microsoft Defender or Windows security.

### Build
The Windows executable is built by the GitHub Actions workflow. The latest successful v1.4 build is available here:
https://github.com/kidsanimationjoy-dotcom/aurixose/actions/runs/47545930059
