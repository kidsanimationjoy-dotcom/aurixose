"""AURIXOSE AI Arrow Agent: conservative form understanding and assisted completion.

This module is intentionally provider-policy-aware. It only proposes/fills factual
profile fields supplied by the user. It never guesses opinions, demographics, consent,
or free-text responses. Submission requires explicit human approval and a provider
automation permission check.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any, Mapping


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


PROFILE_KEYS = {
    "country": ("country", "country of residence", "where do you live"),
    "region": ("state", "province", "region", "city", "town", "where do you live"),
    "language": ("language", "preferred language", "mother tongue"),
    "education": ("education", "highest level of education", "schooling"),
    "employment": ("employment", "work status", "occupation", "job status"),
    "industry": ("industry", "sector you work in"),
    "household_size": ("household size", "people in your household", "number of people"),
    "age_group": ("age group", "age range", "which age range", "how old are you"),
}

BLOCKED_TERMS = (
    "captcha", "recaptcha", "hcaptcha", "verify you are human",
    "one time password", "one-time password", "security code",
)
SUBJECTIVE_TERMS = (
    "opinion", "how do you feel", "what do you think", "satisfied",
    "agree or disagree", "why do you", "describe", "tell us about",
    "in your own words", "purchase intention", "brand preference",
)
CONSENT_TERMS = ("consent", "agree to participate", "terms and conditions", "privacy policy")


@dataclass
class FieldDecision:
    label: str
    kind: str
    profile_key: str | None = None
    proposed_value: str | None = None
    status: str = "needs_review"
    reason: str = ""


@dataclass
class PageAssessment:
    title: str
    decisions: list[FieldDecision] = field(default_factory=list)
    blocked: bool = False
    block_reason: str = ""
    submit_candidate_count: int = 0

    @property
    def ready_for_review(self) -> bool:
        return not self.blocked and all(d.status in {"filled", "not_applicable"} for d in self.decisions)


class ArrowAgentBrain:
    """A bounded decision engine for visible form fields in an authorised browser tab."""

    def __init__(self, profile: Mapping[str, str] | None = None):
        self.profile = {str(k): str(v).strip() for k, v in (profile or {}).items() if str(v).strip()}

    def classify_label(self, label: str) -> tuple[str, str | None]:
        text = _norm(label)
        if any(_norm(term) in text for term in BLOCKED_TERMS):
            return "verification", None
        if any(_norm(term) in text for term in CONSENT_TERMS):
            return "consent", None
        if any(_norm(term) in text for term in SUBJECTIVE_TERMS):
            return "subjective", None
        for key, phrases in PROFILE_KEYS.items():
            if any(_norm(phrase) in text for phrase in phrases):
                return "factual_profile", key
        return "unknown", None

    async def assess_page(self, page: Any) -> PageAssessment:
        title = await page.title()
        assessment = PageAssessment(title=title)
        body_text = ""
        try:
            body_text = (await page.locator("body").inner_text(timeout=2500))[:30000]
        except Exception:
            pass
        body_norm = _norm(body_text)
        if any(_norm(term) in body_norm for term in BLOCKED_TERMS):
            assessment.blocked = True
            assessment.block_reason = "Verification challenge detected; human action is required."

        fields = page.locator("input:visible, select:visible, textarea:visible")
        count = min(await fields.count(), 100)
        for index in range(count):
            element = fields.nth(index)
            try:
                label = await element.get_attribute("aria-label") or ""
                placeholder = await element.get_attribute("placeholder") or ""
                name = await element.get_attribute("name") or ""
                element_id = await element.get_attribute("id") or ""
                label_text = ""
                if element_id:
                    linked = page.locator(f'label[for="{element_id}"]')
                    if await linked.count():
                        label_text = (await linked.first.inner_text())[:300]
                if not label_text:
                    try:
                        label_text = (await element.locator("xpath=ancestor::label[1]").inner_text())[:300]
                    except Exception:
                        pass
                descriptor = " ".join(x for x in (label_text, label, placeholder, name) if x).strip()
                kind, key = self.classify_label(descriptor)
                value = self.profile.get(key, "") if key else ""
                status = "needs_review"
                reason = "Not a recognised factual profile field."
                if kind == "factual_profile" and value:
                    status, reason = "proposed", "Exact user-supplied profile value; review before applying."
                elif kind == "verification":
                    assessment.blocked = True
                    assessment.block_reason = "Verification challenge detected; agent stopped."
                    reason = assessment.block_reason
                elif kind == "subjective":
                    reason = "Requires the user's own opinion or wording."
                elif kind == "consent":
                    reason = "Consent must be read and selected by the user."
                assessment.decisions.append(FieldDecision(descriptor or f"Field {index+1}", kind, key, value or None, status, reason))
            except Exception as exc:
                assessment.decisions.append(FieldDecision(f"Field {index+1}", "unknown", status="needs_review", reason=f"Could not inspect field: {type(exc).__name__}"))

        try:
            assessment.submit_candidate_count = await page.locator('button[type="submit"]:visible, input[type="submit"]:visible').count()
        except Exception:
            assessment.submit_candidate_count = 0
        return assessment

    async def apply_factual_proposals(self, page: Any, assessment: PageAssessment) -> int:
        """Fill only proposed factual fields. Does not click submit."""
        if assessment.blocked:
            return 0
        fields = page.locator("input:visible, select:visible, textarea:visible")
        applied = 0
        for index, decision in enumerate(assessment.decisions):
            if decision.status != "proposed" or not decision.proposed_value:
                continue
            element = fields.nth(index)
            try:
                tag = await element.evaluate("(el) => el.tagName.toLowerCase()")
                if tag == "select":
                    options = await element.locator("option").all_text_contents()
                    match = next((o for o in options if _norm(o) == _norm(decision.proposed_value)), None)
                    if match:
                        await element.select_option(label=match)
                        decision.status = "filled"
                        applied += 1
                elif tag in {"input", "textarea"}:
                    input_type = (await element.get_attribute("type") or "text").lower()
                    if input_type in {"text", "email", "number", "tel", "search"} or tag == "textarea":
                        await element.fill(decision.proposed_value)
                        decision.status = "filled"
                        applied += 1
            except Exception:
                decision.status = "needs_review"
        return applied

    async def submit_after_human_approval(
        self, page: Any, *, human_approved: bool, provider_allows_automation: bool,
        assessment: PageAssessment,
    ) -> bool:
        """Submit only after explicit human approval and provider permission."""
        if not human_approved or not provider_allows_automation or assessment.blocked:
            return False
        if not assessment.ready_for_review or assessment.submit_candidate_count != 1:
            return False
        body = _norm((await page.locator("body").inner_text())[:30000])
        if any(_norm(term) in body for term in BLOCKED_TERMS + CONSENT_TERMS):
            return False
        button = page.locator('button[type="submit"]:visible, input[type="submit"]:visible')
        if await button.count() != 1:
            return False
        await button.click()
        return True
