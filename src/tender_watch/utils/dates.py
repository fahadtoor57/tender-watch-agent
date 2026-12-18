"""Pakistani date parsing (Asia/Karachi)."""

import re
from datetime import datetime
from zoneinfo import ZoneInfo

PKT = ZoneInfo("Asia/Karachi")

_DATE_PATTERNS = (
    r"[A-Z][a-z]{2,8} \d{1,2}, \d{4}",
    r"\d{1,2}[ -][A-Z][a-z]{2,8}[ -]\d{4}",
    r"\d{1,2}[/-]\d{1,2}[/-]\d{4}",
)
DATE_RE = re.compile("(?:" + "|".join(_DATE_PATTERNS) + r")(?:\s+\d{1,2}:\d{2}\s*[AP]M)?")

_DATE_FORMATS = (
    "%b %d, %Y",
    "%B %d, %Y",
    "%d %b %Y",
    "%d %B %Y",
    "%d-%b-%Y",
    "%d/%m/%Y",
    "%d-%m-%Y",
)


def parse_date(value: str | None) -> str | None:
    """Return ISO 8601 with +05:00, or None. Never guesses."""
    if not value:
        return None
    match = DATE_RE.search(" ".join(value.split()))
    if not match:
        return None
    text = match.group(0)
    for date_format in _DATE_FORMATS:
        for suffix in (" %I:%M %p", ""):
            try:
                return datetime.strptime(text, date_format + suffix).replace(tzinfo=PKT).isoformat()
            except ValueError:
                continue
    return None
