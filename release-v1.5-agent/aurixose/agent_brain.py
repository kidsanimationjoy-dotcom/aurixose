"""Private, local-first decision layer for AURIXOSE's visible Arrow Agent.

The optional Ollama bridge runs on loopback only. It classifies a prompt against
profile KEY NAMES; profile values are never sent to the model. The model cannot
write answers. A proposed value must be retrieved from the user's own profile.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class AgentDecision:
    category: str
    profile_key: str | None
    proposed_value: str | None
    explanation: str


class ArrowAgentBrain:
    BLOCKED = (
        "captcha", "recaptcha", "hcaptcha", "verify you are human",
        "security challenge", "one-time password", "one time password",
        "verification code", "security code",
    )
    CONSENT = (
        "consent", "agree to participate", "accept the terms",
        "privacy agreement", "give permission", "terms and conditions",
    )
    SUBJECTIVE = (
        "in your opinion", "what do you think", "how do you feel",
        "why do you", "describe your", "explain your", "your experience",
        "how satisfied", "recommend", "brand preference", "purchase intention",
        "in your own words", "tell us about", "would you buy",
        "how likely are you to", "which brand do you prefer",
        "which product do you prefer", "what is your favourite brand",
    )
    ALIASES = {
        "country of residence": (
            "country of residence", "country you live", "what country do you live",
            "where do you live", "current country", "country where you live",
            "country you currently live in", "which country do you currently live in", "which country are you based in",
            "country you reside in", "where is your primary residence",
        ),
        "age group": (
            "age group", "age range", "age bracket", "how old are you",
            "select your age", "which age category",
        ),
        "city or region": (
            "city", "region", "state or province", "where in the country",
            "city or town", "state of residence", "province of residence",
        ),
        "preferred language": (
            "preferred language", "primary language", "language you speak",
            "language preference", "what language do you speak",
        ),
        "education level": (
            "education level", "highest education", "highest qualification",
            "level of education", "educational attainment",
        ),
        "employment status": (
            "employment status", "work status", "currently employed",
            "employment situation", "are you employed",
        ),
        "industry": (
            "industry", "business sector", "sector you work",
            "industry you work in",
        ),
        "household size": (
            "household size", "people in your household",
            "people live in your home", "number of people in your household",
        ),
    }

    def __init__(
        self,
        ollama_url: str | None = None,
        ollama_model: str | None = None,
        timeout: float = 4.0,
    ):
        self.ollama_url = (ollama_url or os.environ.get(
            "AURIXOSE_OLLAMA_URL", "http://127.0.0.1:11434"
        )).rstrip("/")
        self.ollama_model = (ollama_model or os.environ.get(
            "AURIXOSE_OLLAMA_MODEL", "qwen2.5:3b"
        )).strip()
        self.timeout = max(0.5, min(float(timeout), 8.0))
        self._cache: dict[tuple[str, tuple[str, ...]], str | None] = {}
        self._cache_lock = threading.Lock()
        self._ollama_retry_after = 0.0

    @staticmethod
    def norm(text: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", str(text or "").casefold()).strip()

    def _profile_value(self, profile: Mapping[str, str], canonical_key: str):
        aliases = {self.norm(canonical_key)}
        aliases.update(self.norm(x) for x in self.ALIASES.get(canonical_key, ()))
        for key, value in profile.items():
            if self.norm(key) in aliases and str(value).strip():
                return str(value).strip()
        return None

    def _canonical_for_profile_key(self, key: str) -> str | None:
        normalized = self.norm(key)
        for canonical, aliases in self.ALIASES.items():
            accepted = {self.norm(canonical), *(self.norm(x) for x in aliases)}
            if normalized in accepted:
                return canonical
        return None

    def _local_model_allowed(self) -> bool:
        try:
            parsed = urllib.parse.urlsplit(self.ollama_url)
            return (
                parsed.scheme == "http"
                and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
                and parsed.username is None
                and parsed.password is None
                and not parsed.query
                and not parsed.fragment
            )
        except Exception:
            return False

    def _ollama_profile_key(self, prompt: str, profile: Mapping[str, str]) -> str | None:
        if not self._local_model_allowed() or not self.ollama_model:
            return None
        if time.monotonic() < self._ollama_retry_after:
            return None
        available = [
            str(key) for key, value in profile.items()
            if str(value).strip() and self._canonical_for_profile_key(str(key))
        ][:20]
        if not available:
            return None

        cache_key = (self.norm(prompt), tuple(sorted(self.norm(k) for k in available)))
        with self._cache_lock:
            if cache_key in self._cache:
                return self._cache[cache_key]

        prompt_text = (
            "Classify this form field. Do not answer it. Return JSON only with "
            'the shape {"category":"factual_profile" or "unknown",'
            '"profile_key":"an exact allowed key or empty string"}. '
            "Choose factual_profile only when the question clearly asks for the "
            "same factual attribute as one of the allowed saved profile keys. "
            "For opinions, preferences, experiences, predictions, free text, "
            "consent, identity checks, or anything ambiguous choose unknown. "
            "Never infer a value. Never invent a key.\n"
            f"Allowed profile keys: {json.dumps(available, ensure_ascii=False)}\n"
            f"Form field: {prompt[:1200]}"
        )
        payload = json.dumps({
            "model": self.ollama_model,
            "prompt": prompt_text,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "num_predict": 80},
        }).encode("utf-8")
        request = urllib.request.Request(
            self.ollama_url + "/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        selected = None
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                outer = json.loads(response.read().decode("utf-8"))
            result = json.loads(outer.get("response", "{}"))
            if result.get("category") == "factual_profile":
                candidate = self.norm(result.get("profile_key", ""))
                selected = next(
                    (key for key in available if self.norm(key) == candidate),
                    None,
                )
        except Exception:
            selected = None
            self._ollama_retry_after = time.monotonic() + 30.0
        else:
            self._ollama_retry_after = 0.0

        with self._cache_lock:
            if len(self._cache) >= 128:
                self._cache.clear()
            self._cache[cache_key] = selected
        return selected

    def decide(self, prompt: str, profile: Mapping[str, str]) -> AgentDecision:
        q = self.norm(prompt)
        if any(self.norm(term) in q for term in self.BLOCKED):
            return AgentDecision(
                "verification", None, None,
                "Verification must be completed by you; Arrow stopped.",
            )
        if any(self.norm(term) in q for term in self.CONSENT):
            return AgentDecision(
                "consent", None, None,
                "Read the notice and make the consent decision yourself.",
            )
        if any(self.norm(term) in q for term in self.SUBJECTIVE):
            return AgentDecision(
                "subjective", None, None,
                "This asks for your own opinion or experience.",
            )

        for key, aliases in self.ALIASES.items():
            if any(self.norm(alias) in q for alias in aliases):
                value = self._profile_value(profile, key)
                if value:
                    return AgentDecision(
                        "factual_profile", key, value,
                        "Matched a factual field to a value you saved; review it before use.",
                    )
                return AgentDecision(
                    "factual_profile_missing", key, None,
                    "This factual field has no matching value in your saved profile.",
                )

        # Optional local semantic classification. Only an exact saved key is accepted.
        selected_key = self._ollama_profile_key(prompt, profile)
        if selected_key:
            canonical = self._canonical_for_profile_key(selected_key)
            value = self._profile_value(profile, canonical) if canonical else None
            if value:
                return AgentDecision(
                    "factual_profile", canonical, value,
                    "Matched by your optional local AI model to a saved profile field; review it.",
                )

        return AgentDecision(
            "unknown", None, None,
            "Not confidently understood; no answer was guessed or filled.",
        )
