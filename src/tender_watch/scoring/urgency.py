"""Deadline and urgency calculation in Pakistan time."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

PKT = timezone(timedelta(hours=5), "PKT")  # Pakistan has no daylight saving
URGENT_DAYS = 7


@dataclass(frozen=True)
class Urgency:
    days_left: int | None
    is_urgent: bool
    is_closed: bool


def get_urgency(closing: date | datetime | None, now: datetime | None = None) -> Urgency:
    if closing is None:
        return Urgency(None, False, False)
    now = (now or datetime.now(PKT)).astimezone(PKT)
    if not isinstance(closing, datetime):
        closing = datetime.combine(closing, time(23, 59, 59))
    closing = closing.replace(tzinfo=PKT) if closing.tzinfo is None else closing.astimezone(PKT)
    days = (closing.date() - now.date()).days
    closed = closing < now
    return Urgency(days, not closed and days <= URGENT_DAYS, closed)
