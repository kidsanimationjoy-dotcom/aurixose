# AURIXOSE v1.5 AI Arrow Agent — development branch

This branch starts the AI Arrow Agent Engine work while preserving the original AURIXOSE interface.

## First engine milestone
- A bounded decision engine classifies visible form fields.
- It only proposes factual values explicitly supplied in the user's profile.
- It never invents answers or answers opinions, consent, free text, unknown prompts, or verification challenges.
- It can fill matching factual fields, but it does not submit by itself.
- Submission requires an explicit user approval and a provider permission flag, and is blocked if consent or verification appears.

## Current status
This is the first isolated engine module and unit-test set. It is not yet wired into the desktop UI, visible arrow controller, or browser queue. Do not treat this branch as a downloadable release.
