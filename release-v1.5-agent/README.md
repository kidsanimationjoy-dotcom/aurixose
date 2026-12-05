# AURIXOSE v1.6.0 — Local AI Arrow Agent

This upgrade builds on the integrated v1.5 desktop agent.

- Safety-first deterministic classification remains the baseline.
- Optional local Ollama semantic matching can map unfamiliar wording to an exact saved profile key.
- The local model receives the question and allowed profile key names only; profile values are not sent.
- Only values already saved by the user can be proposed.
- The model endpoint is restricted to localhost/loopback. No remote model API or API key is used.
- Unknown, subjective, consent and verification prompts remain for the user.
- The queue opens candidate pages for review; automatic submission stays disabled.
