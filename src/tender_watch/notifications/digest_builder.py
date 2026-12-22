"""Build and send the daily tender digest."""

from __future__ import annotations

import logging
from collections.abc import Iterable, Sequence
from datetime import datetime

from .base import PKT, NotificationError, Notifier, SentLog, TenderAlert, to_pkt

logger = logging.getLogger(__name__)


def days_left(tender: TenderAlert, now: datetime) -> int:
    return (to_pkt(tender.deadline).date() - to_pkt(now).date()).days


def select_tenders(
    tenders: Iterable[TenderAlert], now: datetime, min_score: int = 60, top_n: int = 5
) -> list[TenderAlert]:
    """Open, relevant tenders: highest score first, then nearest deadline."""
    eligible = [t for t in tenders if t.score >= min_score and to_pkt(t.deadline) > to_pkt(now)]
    eligible.sort(key=lambda t: (-t.score, to_pkt(t.deadline)))
    return eligible[:top_n]


def format_tender(tender: TenderAlert, now: datetime) -> str:
    left = days_left(tender, now)
    urgent = "🔴 URGENT " if left <= 7 else ""
    when = "today" if left == 0 else f"in {left} day(s)"
    return (
        f"{urgent}[{tender.score}/100] {tender.title}\n"
        f"🏢 {tender.organization}\n"
        f"📅 {to_pkt(tender.deadline):%d %b %Y, %I:%M %p} ({when})\n"
        f"💡 {tender.reason}\n"
        f"🔗 {tender.url}"
    )


def send_daily_digest(
    tenders: Sequence[TenderAlert],
    notifiers: Iterable[Notifier],
    log: SentLog,
    now: datetime | None = None,
    min_score: int = 60,
    top_n: int = 5,
) -> dict[str, int]:
    """Send unsent tenders on each channel. Returns the count sent per channel."""
    now = now or datetime.now(PKT)
    results: dict[str, int] = {}
    for notifier in notifiers:
        prefix = f"digest:{notifier.name}:"
        fresh = [t for t in tenders if not log.was_sent(prefix + t.tender_number)]
        selected = select_tenders(fresh, now, min_score, top_n)
        results[notifier.name] = 0
        if not selected:
            continue
        body = "\n\n".join(format_tender(t, now) for t in selected)
        try:
            notifier.send(f"Tender Watch: {len(selected)} tender(s) for you", body)
        except NotificationError:
            logger.exception("Digest failed on %s", notifier.name)
            continue  # not marked, so the next run tries again
        for tender in selected:
            log.mark_sent(prefix + tender.tender_number)
        results[notifier.name] = len(selected)
    return results
