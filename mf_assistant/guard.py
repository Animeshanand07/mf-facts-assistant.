"""Decide what kind of question this is before any retrieval happens.

Order matters: personal data is checked first, then advice, then performance,
then out-of-scope AMCs. Only 'factual' questions reach the RAG step.
"""
from __future__ import annotations
import re
from dataclasses import dataclass

from .config import SCHEMES

PII_PATTERNS = {
    "PAN": re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.I),
    "Aadhaar": re.compile(r"\b[2-9][0-9]{3}[\s-]?[0-9]{4}[\s-]?[0-9]{4}\b"),
    "phone number": re.compile(r"(?:\+?91[\s-]?)?\b[6-9][0-9]{9}\b"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "OTP": re.compile(r"\b(?:otp|one[\s-]?time[\s-]?password)\b\D{0,15}\d{4,8}\b", re.I),
    "account or folio number": re.compile(r"\b(?:account|a/c|acct|folio)\s*(?:no\.?|number|#)?\s*[:\-]?\s*\d{6,18}\b", re.I),
}

ADVICE_PATTERNS = [
    r"\bshould i\b", r"\bshall i\b", r"\bis it (?:a )?(?:good|wise|safe|right) (?:time|idea|choice|fund|investment)",
    r"\bwhich (?:one|fund|scheme)?\s*(?:is|should|would)?\s*(?:be )?(?:better|best)\b", r"\bbetter than\b",
    r"\bbest (?:fund|scheme|option|mutual fund)\b", r"\brecommend", r"\bsuggest (?:a|me|some|which)\b",
    r"\b(?:buy|sell|exit|redeem|switch|hold|stop)\b.*\b(?:now|or not|today)\b", r"\bworth (?:it|investing)\b",
    r"\bmy portfolio\b", r"\ballocat(?:e|ion)\b.*\b(?:my|i)\b", r"\bhow much should\b", r"\bgood investment\b",
    r"\bcan i invest\b.*\b(?:all|my savings|salary)\b",
]

PERFORMANCE_PATTERNS = [
    r"\breturns?\b", r"\bcagr\b", r"\bperform(?:ance|ed|ing)?\b", r"\bxirr\b", r"\bhow much (?:will|would|can) .* (?:grow|make|earn|become)\b",
    r"\bbeat(?:en|s)? the (?:index|benchmark|market)\b", r"\bnav (?:history|growth|trend)\b", r"\bprofit\b",
]

OTHER_AMCS = [
    "sbi", "icici", "axis", "kotak", "nippon", "parag parikh", "ppfas", "mirae", "uti", "dsp", "tata",
    "aditya birla", "quant", "motilal", "franklin", "canara", "edelweiss", "bandhan", "hsbc", "invesco",
]


@dataclass
class Route:
    kind: str  # "pii" | "advice" | "performance" | "out_of_scope" | "factual"
    detail: str = ""
    scheme: str | None = None


def detect_pii(text: str) -> list[str]:
    return [label for label, pat in PII_PATTERNS.items() if pat.search(text)]


def detect_scheme(text: str) -> str | None:
    t = text.lower()
    for key, info in SCHEMES.items():
        if any(alias in t for alias in info["aliases"]):
            return key
    return None


def classify(text: str) -> Route:
    t = text.strip()
    low = t.lower()
    scheme = detect_scheme(low)

    found = detect_pii(t)
    if found:
        return Route("pii", ", ".join(found), scheme)
    if any(re.search(p, low) for p in ADVICE_PATTERNS):
        return Route("advice", "", scheme)
    if any(re.search(p, low) for p in PERFORMANCE_PATTERNS):
        return Route("performance", "", scheme)
    other = next((a for a in OTHER_AMCS if re.search(rf"\b{re.escape(a)}\b", low)), None)
    if other and "hdfc" not in low:
        return Route("out_of_scope", other.upper(), scheme)
    return Route("factual", "", scheme)
