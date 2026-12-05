"""Local decision layer for AURIXOSE's visible Arrow Agent."""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Mapping

@dataclass(frozen=True)
class AgentDecision:
    category: str
    profile_key: str | None
    proposed_value: str | None
    explanation: str

class ArrowAgentBrain:
    BLOCKED=("captcha","recaptcha","hcaptcha","verify you are human","security challenge","one-time password")
    CONSENT=("consent","agree to participate","accept the terms","privacy agreement","give permission")
    SUBJECTIVE=("in your opinion","what do you think","how do you feel","why do you","describe your","explain your","your experience","how satisfied","recommend")
    ALIASES={
      "country of residence":("country of residence","country you live","what country do you live","where do you live","current country"),
      "age group":("age group","age range","age bracket","how old are you"),
      "city or region":("city","region","state or province","where in the country"),
      "preferred language":("preferred language","primary language","language you speak"),
      "education level":("education level","highest education","highest qualification"),
      "employment status":("employment status","work status","currently employed"),
      "industry":("industry","business sector","sector you work"),
      "household size":("household size","people in your household","people live in your home"),
    }
    @staticmethod
    def norm(text):
        return re.sub(r"[^a-z0-9]+"," ",str(text or "").casefold()).strip()
    def decide(self,prompt:str,profile:Mapping[str,str])->AgentDecision:
        q=self.norm(prompt)
        if any(self.norm(t) in q for t in self.BLOCKED): return AgentDecision("verification",None,None,"Verification must be completed by you.")
        if any(self.norm(t) in q for t in self.CONSENT): return AgentDecision("consent",None,None,"Read and decide on consent yourself.")
        if any(self.norm(t) in q for t in self.SUBJECTIVE): return AgentDecision("subjective",None,None,"This requires your own opinion or experience.")
        for key,aliases in self.ALIASES.items():
            if any(self.norm(a) in q for a in aliases):
                value=next((str(v).strip() for k,v in profile.items() if self.norm(k)==self.norm(key) and str(v).strip()),None)
                if value: return AgentDecision("factual_profile",key,value,"Matched an exact fact from your saved profile; review before using.")
                return AgentDecision("factual_profile_missing",key,None,"No value is saved for this factual field.")
        return AgentDecision("unknown",None,None,"Not confidently understood; left for your review.")
