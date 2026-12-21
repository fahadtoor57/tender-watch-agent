from datetime import date
from typing import Any

import pytest

from tender_watch.models.extraction_schemas import (
    Checklist,
    ChecklistCategory,
    ChecklistItem,
    ContactInfo,
    Evidence,
    ProcurementCategory,
    TenderDetails,
    ValidationResult,
)
from tender_watch.processing.validator import TenderValidator, find_page

SOURCE = """Ministry of Examples, Islamabad, invites bids for Supply of Laptops.
Tender No. ME-2026-14. Bids close on 15/01/2027 at 11:00 AM.
\fEstimated cost Rs. 2.5 million. Bid security Rs. 50,000.
Bidders must be registered for sales tax."""

validator = TenderValidator(today=date(2026, 12, 21))


def make_tender(**changes: Any) -> TenderDetails:
    values: dict[str, Any] = {
        "title": "Supply of Laptops",
        "reference_number": "ME-2026-14",
        "department": "Ministry of Examples",
        "location": "Islamabad",
        "category": ProcurementCategory.GOODS,
        "estimated_budget": 2_500_000,
        "currency": "PKR",
        "publication_date": date(2026, 12, 20),
        "submission_deadline": date(2027, 1, 15),
        "submission_time": "11:00",
        "bid_security_amount": 50_000,
        "bid_security_percent": None,
        "contact": ContactInfo(name=None, email=None, phone=None),
        "eligibility_criteria": ["Registered for sales tax"],
        "required_documents": [],
        "technical_requirements": [],
        "evidence": [
            Evidence(field="reference_number", quote="Tender No. ME-2026-14"),
            Evidence(field="submission_deadline", quote="close on 15/01/2027"),
            Evidence(field="submission_time", quote="at 11:00 AM"),
            Evidence(field="estimated_budget", quote="Rs. 2.5 million"),
            Evidence(field="bid_security_amount", quote="Bid security Rs. 50,000"),
        ],
    }
    values.update(changes)
    return TenderDetails.model_validate(values)


def codes(result: ValidationResult) -> set[str]:
    return {issue.code for issue in result.issues}


def test_clean_tender_has_no_issues() -> None:
    assert validator.validate(make_tender(), SOURCE).issues == []


@pytest.mark.parametrize(
    "changes, code",
    [
        ({"title": None}, "missing_required"),
        ({"department": "  "}, "missing_required"),
        ({"publication_date": date(2027, 2, 1)}, "date_order"),
        ({"submission_time": "11 AM"}, "bad_time"),
        ({"estimated_budget": 0}, "non_positive_amount"),
        ({"bid_security_percent": 120}, "bad_percent"),
        ({"bid_security_amount": 3_000_000}, "security_exceeds_budget"),
        ({"currency": "Rs."}, "bad_currency"),
    ],
)
def test_errors(changes: dict[str, Any], code: str) -> None:
    result = validator.validate(make_tender(**changes), SOURCE)
    assert not result.is_valid
    assert code in codes(result)


@pytest.mark.parametrize(
    "changes, code",
    [
        ({"currency": None}, "missing_currency"),
        ({"contact": ContactInfo(name=None, email="a.b", phone=None)}, "bad_email"),
        ({"evidence": []}, "unsupported_value"),
    ],
)
def test_warnings_do_not_invalidate(changes: dict[str, Any], code: str) -> None:
    result = validator.validate(make_tender(**changes), SOURCE)
    assert result.is_valid
    assert code in codes(result)


def test_null_optional_fields_are_accepted() -> None:
    tender = make_tender(location=None, category=None)
    assert validator.validate(tender, SOURCE).is_valid


def test_past_deadline_is_flagged() -> None:
    result = TenderValidator(today=date(2027, 2, 1)).validate(make_tender(), SOURCE)
    assert "deadline_passed" in codes(result)


def test_invented_quote_is_rejected() -> None:
    tender = make_tender(evidence=[Evidence(field="estimated_budget", quote="Rs. 9 million")])
    assert "quote_not_found" in codes(validator.validate(tender, SOURCE))


def test_page_numbers() -> None:
    assert find_page("ME-2026-14", SOURCE) == 1
    assert find_page("rs. 2.5 MILLION", SOURCE) == 2
    assert find_page("not there", SOURCE) is None
    assert find_page("Laptops", "single page of Laptops") is None


def test_checklist_flags_bad_quote_and_duplicate() -> None:
    good = ChecklistItem(
        requirement="Register for sales tax",
        category=ChecklistCategory.ELIGIBILITY,
        mandatory=True,
        source_quote="registered for sales tax",
    )
    bad = good.model_copy(update={"source_quote": "ISO 9001"})
    result = validator.validate_checklist(Checklist(items=[good, bad]), SOURCE)
    assert codes(result) == {"quote_not_found", "duplicate_item"}
