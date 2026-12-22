"""Hard filters. Missing data gives a warning, never a rejection."""

import re
from dataclasses import dataclass, field
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from .profile import CompanyProfile
from .urgency import get_urgency


class TenderInput(BaseModel):
    """Fields needed for scoring. Extra fields are ignored."""

    model_config = ConfigDict(extra="ignore")

    tender_number: str
    title: str
    organization: str | None = None
    location: str | None = None
    category: str | None = None
    sector: str | None = None
    scope: str | None = None
    estimated_cost: float | None = None
    closing_date: datetime | date | None = None
    eligibility: str | list[str] | None = None


@dataclass
class RuleResult:
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.failures


PROVINCES = {
    "punjab": ["lahore", "rawalpindi", "faisalabad", "multan", "gujranwala", "sialkot"],
    "sindh": ["karachi", "hyderabad", "sukkur", "larkana"],
    "kp": ["peshawar", "abbottabad", "mardan", "swat", "khyber pakhtunkhwa"],
    "balochistan": ["quetta", "gwadar", "turbat"],
    "islamabad": ["ict"],
}
REGISTRATIONS = {
    "NTN": r"\bNTN\b",
    "GST": r"\b(GST|STRN|sales tax)\b",
    "PEC": r"\bPEC\b|Pakistan Engineering Council",
    "PSEB": r"\bPSEB\b",
    "EPADS": r"\bE-?PADS\b.{0,30}regist|regist.{0,30}\bE-?PADS\b",
}


def _has_word(word: str, text: str) -> bool:
    return re.search(rf"\b{re.escape(word)}\b", text) is not None


def location_matches(location: str, preferred: list[str]) -> bool:
    text = location.lower()
    for pref in (p.lower() for p in preferred):
        if pref in ("pakistan", "nationwide"):
            return True
        if any(_has_word(name, text) for name in [pref, *PROVINCES.get(pref, [])]):
            return True
    return False


def apply_rules(
    tender: TenderInput, profile: CompanyProfile, now: datetime | None = None
) -> RuleResult:
    result = RuleResult()

    if get_urgency(tender.closing_date, now).is_closed:
        result.failures.append("Tender is closed")
    elif tender.closing_date is None:
        result.warnings.append("Closing date unknown")

    if profile.categories:
        if not tender.category:
            result.warnings.append("Category unknown")
        elif tender.category.lower() not in {c.lower() for c in profile.categories}:
            result.failures.append(f"Category '{tender.category}' not wanted")

    if profile.locations:
        if not tender.location:
            result.warnings.append("Location unknown")
        elif not location_matches(tender.location, profile.locations):
            result.failures.append(f"Location '{tender.location}' outside preferred areas")

    cost = tender.estimated_cost
    if cost is None:
        result.warnings.append("Estimated cost not stated")
    elif cost < profile.budget_min or (
        profile.budget_max is not None and cost > profile.budget_max
    ):
        result.failures.append("Estimated cost outside budget range")

    text = tender.eligibility or ""
    if isinstance(text, list):
        text = " ".join(text)
    if not text:
        result.warnings.append("Eligibility not stated")
    owned = {r.upper() for r in profile.registrations}
    for name, pattern in REGISTRATIONS.items():
        if name not in owned and re.search(pattern, text, re.IGNORECASE):
            result.failures.append(f"Requires {name} registration")

    return result
