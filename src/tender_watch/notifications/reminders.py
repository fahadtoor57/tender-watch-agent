"""3-day and 1-day deadline reminders."""

from __future__ import annotations

import logging
from collections.abc import Iterable, Sequence
from datetime import datetime

from .base import PKT, NotificationError, Notifier, SentLog, TenderAlert, to_pkt
from .digest_builder import days_left, format_tender

logger = logging.getLogger(__name__)


def reminder_stage(tender: TenderAlert, now: datetime) -> int | None:
    """Return 3 or 1 when a reminder is due, otherwise None."""
    if to_pkt(tender.deadline) <= to_pkt(now):
        return None
    left = days_left(tender, now)
    if left <= 1:
        return 1
    return 3 if left <= 3 else None


def send_reminders(
    tenders: Sequence[TenderAlert],
    notifiers: Iterable[Notifier],
    log: SentLog,
    now: datetime | None = None,
    min_score: int = 60,
) -> int:
    now = now or datetime.now(PKT)
    sent = 0
    for notifier in notifiers:
        for tender in tenders:
            stage = reminder_stage(tender, now)
            if stage is None or tender.score < min_score:
                continue
            # The deadline is in the key, so an extended tender is reminded again.
            key = (
                f"reminder{stage}:{notifier.name}:{tender.tender_number}:"
                f"{to_pkt(tender.deadline):%Y-%m-%d}"
            )
            if log.was_sent(key):
                continue
            try:
                notifier.send(f"⏰ Deadline reminder ({stage}-day)", format_tender(tender, now))
            except NotificationError:
                logger.exception("Reminder failed on %s", notifier.name)
                continue
            log.mark_sent(key)
            sent += 1
    return sent
