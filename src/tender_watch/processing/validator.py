"""Deterministic checks on LLM output. No network calls."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime, timedelta, timezone

from tender_watch.models.extraction_schemas import (
    Checklist,
    Severity,
    TenderDetails,
    ValidationIssue,
    ValidationResult,
)

PKT = timezone(timedelta(hours=5))
REQUIRED_FIELDS = ("title", "department", "submission_deadline")
GROUNDED_FIELDS = (
    "reference_number",
    "estimated_budget",
    "submission_deadline",
    "submission_time",
    "bid_security_amount",
    "bid_security_percent",
)
TIME_RE = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d")
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
CURRENCY_RE = re.compile(r"[A-Z]{3}")


def normalise(text: str) -> str:
    """Ignore differences in case, spacing and Unicode form."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def is_quoted(quote: str, source: str) -> bool:
    needle = normalise(quote)
    return bool(needle) and needle in normalise(source)


def find_page(quote: str, source: str) -> int | None:
    """Page number of a quote when pages are separated by form feeds (\\f)."""
    if "\f" not in source:
        return None
    for number, page in enumerate(source.split("\f"), start=1):
        if is_quoted(quote, page):
            return number
    return None


def _issue(
    code: str, field: str, message: str, severity: Severity = Severity.ERROR
) -> ValidationIssue:
    return ValidationIssue(code=code, field=field, message=message, severity=severity)


class TenderValidator:
    def __init__(self, today: date | None = None) -> None:
        self._today = today

    def validate(self, data: TenderDetails, source_text: str) -> ValidationResult:
        issues: list[ValidationIssue] = []

        for name in REQUIRED_FIELDS:
            value = getattr(data, name)
            if value is None or (isinstance(value, str) and not value.strip()):
                issues.append(_issue("missing_required", name, f"{name} is missing"))

        today = self._today or datetime.now(PKT).date()
        deadline, published = data.submission_deadline, data.publication_date
        if deadline and deadline < today:
            issues.append(
                _issue(
                    "deadline_passed",
                    "submission_deadline",
                    "deadline has passed",
                    Severity.WARNING,
                )
            )
        if deadline and published and deadline < published:
            issues.append(
                _issue("date_order", "submission_deadline", "deadline is before publication date")
            )

        time = data.submission_time
        if time is not None and not TIME_RE.fullmatch(time):
            issues.append(_issue("bad_time", "submission_time", "expected HH:MM"))

        budget, security = data.estimated_budget, data.bid_security_amount
        for name, amount in (("estimated_budget", budget), ("bid_security_amount", security)):
            if amount is not None and amount <= 0:
                issues.append(_issue("non_positive_amount", name, "must be above zero"))
        if budget and security and security > budget:
            issues.append(
                _issue(
                    "security_exceeds_budget",
                    "bid_security_amount",
                    "bid security is larger than the budget",
                )
            )

        percent = data.bid_security_percent
        if percent is not None and not 0 < percent <= 100:
            issues.append(_issue("bad_percent", "bid_security_percent", "must be in (0, 100]"))

        if (budget is not None or security is not None) and not data.currency:
            issues.append(
                _issue(
                    "missing_currency", "currency", "amount without a currency", Severity.WARNING
                )
            )
        if data.currency and not CURRENCY_RE.fullmatch(data.currency):
            issues.append(_issue("bad_currency", "currency", "expected a 3-letter ISO 4217 code"))

        email = data.contact.email
        if email and not EMAIL_RE.fullmatch(email):
            issues.append(
                _issue("bad_email", "contact.email", "email looks malformed", Severity.WARNING)
            )

        # A found quote proves the text exists, not that it supports the value.
        quoted: set[str] = set()
        for item in data.evidence:
            if is_quoted(item.quote, source_text):
                quoted.add(item.field)
            else:
                issues.append(
                    _issue("quote_not_found", item.field, "quote is not in the source document")
                )

        for name in GROUNDED_FIELDS:
            if getattr(data, name) is not None and name not in quoted:
                issues.append(
                    _issue("unsupported_value", name, "no verified quote", Severity.WARNING)
                )

        return ValidationResult(issues=issues)

    def validate_checklist(self, checklist: Checklist, source_text: str) -> ValidationResult:
        issues: list[ValidationIssue] = []
        seen: set[str] = set()

        if not checklist.items:
            issues.append(
                _issue("empty_checklist", "items", "no requirements found", Severity.WARNING)
            )

        for index, item in enumerate(checklist.items):
            field = f"items[{index}]"
            if not is_quoted(item.source_quote, source_text):
                issues.append(
                    _issue("quote_not_found", field, "quote is not in the source document")
                )
            key = normalise(item.requirement)
            if key in seen:
                issues.append(
                    _issue("duplicate_item", field, "requirement is repeated", Severity.WARNING)
                )
            seen.add(key)

        return ValidationResult(issues=issues)
