from datetime import datetime, timedelta

from tender_watch.notifications.base import (
    PKT,
    NotificationError,
    Notifier,
    SentLog,
    TenderAlert,
)
from tender_watch.notifications.digest_builder import select_tenders, send_daily_digest
from tender_watch.notifications.reminders import send_reminders

NOW = datetime(2026, 1, 10, 9, 0, tzinfo=PKT)


class FakeNotifier(Notifier):
    name = "fake"

    def __init__(self, fail=False):
        self.fail = fail
        self.messages = []

    def send(self, subject, body):
        if self.fail:
            raise NotificationError("down")
        self.messages.append(body)


def make(number, score, days):
    return TenderAlert(
        number,
        f"Tender {number}",
        "Org",
        NOW + timedelta(days=days),
        score,
        "Matches profile",
        "https://example.com",
    )


def test_select_sorts_and_filters():
    tenders = [make("A", 70, 5), make("B", 90, 9), make("C", 40, 5), make("D", 99, -1)]
    assert [t.tender_number for t in select_tenders(tenders, NOW)] == ["B", "A"]


def test_digest_is_not_sent_twice(tmp_path):
    log, notifier = SentLog(tmp_path / "n.db"), FakeNotifier()
    for _ in range(2):
        send_daily_digest([make("A", 80, 5)], [notifier], log, NOW)
    assert len(notifier.messages) == 1


def test_failed_send_is_retried_next_run(tmp_path):
    log = SentLog(tmp_path / "n.db")
    send_daily_digest([make("A", 80, 5)], [FakeNotifier(fail=True)], log, NOW)
    assert send_daily_digest([make("A", 80, 5)], [FakeNotifier()], log, NOW) == {"fake": 1}


def test_reminders_at_three_days_and_one_day(tmp_path):
    log, notifier = SentLog(tmp_path / "n.db"), FakeNotifier()
    tender = make("A", 80, 3)
    assert send_reminders([tender], [notifier], log, NOW) == 1
    assert send_reminders([tender], [notifier], log, NOW) == 0
    assert send_reminders([tender], [notifier], log, NOW + timedelta(days=2)) == 1
