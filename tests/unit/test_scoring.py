from datetime import date, datetime

import pytest

from tender_watch.scoring import (
    CompanyProfile,
    FeedbackStore,
    LLMScorer,
    TenderInput,
    score_tender,
)
from tender_watch.scoring.urgency import PKT, get_urgency

NOW = datetime(2026, 12, 22, 10, 0, tzinfo=PKT)
PROFILE = CompanyProfile(
    name="Demo",
    sectors=["IT"],
    categories=["Goods"],
    locations=["Punjab"],
    budget_max=1_000_000,
    registrations=["NTN"],
)


def tender(**changes):
    data = dict(
        tender_number="T1",
        title="IT equipment",
        sector="IT",
        category="Goods",
        location="Lahore",
        estimated_cost=500_000,
        closing_date=date(2026, 12, 29),
        eligibility="NTN required",
    )
    return TenderInput(**{**data, **changes})


def fake(reply):
    return LLMScorer(llm=lambda _: reply, cache_path=None)


GOOD = fake('```json\n{"score": 80, "reason": "Good IT match"}\n```')


def test_llm_score_and_urgency():
    result = score_tender(tender(), PROFILE, GOOD, now=NOW)
    assert (result.score, result.method, result.is_urgent) == (80, "llm", True)
    assert result.reason.endswith("(deadline in 7 days)")


@pytest.mark.parametrize(
    "changes",
    [
        {"category": "Works"},
        {"location": "Karachi"},
        {"estimated_cost": 2_000_000},
        {"eligibility": "PEC registration"},
        {"closing_date": date(2026, 12, 21)},
    ],
)
def test_hard_filters(changes):
    result = score_tender(tender(**changes), PROFILE, GOOD, now=NOW)
    assert (result.score, result.method) == (0, "rules")


def test_missing_data_is_not_rejected():
    result = score_tender(tender(location=None, estimated_cost=None), PROFILE, GOOD, now=NOW)
    assert result.score == 80
    assert len(result.warnings) == 2


@pytest.mark.parametrize("reply", ["not json", '{"score": 500, "reason": "x"}'])
def test_bad_llm_reply_uses_fallback(reply):
    assert score_tender(tender(), PROFILE, fake(reply), now=NOW).method == "keyword_fallback"


def test_feedback(tmp_path):
    store = FeedbackStore(tmp_path / "f.json")
    store.record("A", "IT", True)
    store.record("A", "IT", True)
    assert score_tender(tender(), PROFILE, GOOD, store, NOW).score == 83


def test_not_urgent_after_seven_days():
    assert not get_urgency(date(2026, 12, 30), NOW).is_urgent
