"""Scoring workflow: rules -> LLM score -> feedback -> urgency."""

import logging
import re
from datetime import datetime

from pydantic import BaseModel

from .feedback import FeedbackStore
from .llm_scorer import LLMScorer
from .profile import CompanyProfile, load_profile
from .rules import TenderInput, apply_rules
from .urgency import get_urgency

logger = logging.getLogger(__name__)


class ScoreResult(BaseModel):
    tender_number: str
    score: int
    reason: str
    method: str  # "rules", "llm" or "keyword_fallback"
    is_urgent: bool
    days_left: int | None
    warnings: list[str]


def keyword_score(tender: TenderInput, profile: CompanyProfile) -> tuple[int, str]:
    """Simple backup used only when the LLM is unavailable."""
    text = " ".join(filter(None, [tender.title, tender.sector, tender.scope])).lower()
    # Match whole words only, allowing a plural "s"
    hits = [s for s in profile.sectors if re.search(rf"\b{re.escape(s.lower())}s?\b", text)]
    if hits:
        return min(100, 50 + 15 * len(hits)), f"Matches sectors: {', '.join(hits)}"
    return 20, "No sector keyword match"


def score_tender(
    tender: TenderInput,
    profile: CompanyProfile,
    scorer: LLMScorer,
    feedback: FeedbackStore | None = None,
    now: datetime | None = None,
) -> ScoreResult:
    rules = apply_rules(tender, profile, now)
    urgency = get_urgency(tender.closing_date, now)

    if not rules.passed:
        score, reason, method = 0, "; ".join(rules.failures), "rules"
    else:
        try:
            llm = scorer.score(tender, profile)
            score, reason, method = llm.score, llm.reason, "llm"
        except RuntimeError as exc:
            logger.warning("%s: %s", tender.tender_number, exc)
            score, reason = keyword_score(tender, profile)
            method = "keyword_fallback"
        if feedback:
            score = max(0, min(100, score + feedback.adjustment(tender.sector)))

    reason = " ".join(reason.split())
    if urgency.days_left is not None and not urgency.is_closed:
        reason += f" (deadline in {urgency.days_left} days)"

    return ScoreResult(
        tender_number=tender.tender_number,
        score=score,
        reason=reason,
        method=method,
        is_urgent=urgency.is_urgent,
        days_left=urgency.days_left,
        warnings=rules.warnings,
    )


__all__ = [
    "CompanyProfile",
    "FeedbackStore",
    "LLMScorer",
    "ScoreResult",
    "TenderInput",
    "load_profile",
    "score_tender",
]
