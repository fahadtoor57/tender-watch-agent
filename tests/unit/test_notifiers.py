"""Telegram, email and reminder tests. Nothing is sent over the network."""

import io
import smtplib
import urllib.error
from datetime import datetime, timedelta
from email.message import Message
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from tender_watch.notifications.base import PKT, NotificationError, SentLog, TenderAlert
from tender_watch.notifications.email_smtp import EmailNotifier
from tender_watch.notifications.reminders import reminder_stage, send_reminders
from tender_watch.notifications.telegram import TelegramNotifier, split_message

URLOPEN = "urllib.request.urlopen"
NOW = datetime(2026, 1, 10, 9, 0, tzinfo=PKT)


def http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("url", code, "error", Message(), io.BytesIO())


def test_split_message_respects_limit() -> None:
    parts = split_message("aaaa\n\nbbbb\n\ncccc", limit=8)
    assert parts == ["aaaa", "bbbb", "cccc"]


def test_telegram_sends() -> None:
    with patch(URLOPEN) as urlopen:
        TelegramNotifier("token", "1").send("subject", "body")
    assert urlopen.call_count == 1


@pytest.mark.parametrize(
    ("error", "calls"),
    [(http_error(401), 1), (http_error(500), 3), (urllib.error.URLError("down"), 3)],
)
def test_telegram_failures(error: Exception, calls: int) -> None:
    with patch(URLOPEN, side_effect=error) as urlopen, patch("time.sleep"):
        with pytest.raises(NotificationError) as caught:
            TelegramNotifier("secret-token", "1").send("subject", "body")
    assert urlopen.call_count == calls
    assert "secret-token" not in str(caught.value)


def test_missing_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "SMTP_HOST"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(NotificationError):
        TelegramNotifier.from_env()
    with pytest.raises(NotificationError):
        EmailNotifier.from_env()


@pytest.mark.parametrize(("port", "target"), [(587, "SMTP"), (465, "SMTP_SSL")])
def test_email_sends(port: int, target: str) -> None:
    server = MagicMock()
    with patch.object(smtplib, target, return_value=server):
        EmailNotifier("host", port, "user", "pw", "a@x.com", "b@x.com").send("s", "b")
    server.send_message.assert_called_once()
    assert server.starttls.called == (port == 587)


def test_email_failure() -> None:
    with patch.object(smtplib, "SMTP", side_effect=OSError("down")):
        with pytest.raises(NotificationError):
            EmailNotifier("host", 587, "", "", "a@x.com", "b@x.com").send("s", "b")


def test_reminder_skips_and_failures(tmp_path: Path) -> None:
    def make(score: int, days: int) -> TenderAlert:
        return TenderAlert("A", "T", "O", NOW + timedelta(days=days), score, "r", "u")

    notifier = MagicMock()
    notifier.name = "fake"
    notifier.send.side_effect = NotificationError("down")
    log = SentLog(tmp_path / "n.db")
    assert reminder_stage(make(80, -1), NOW) is None
    assert send_reminders([make(10, 1)], [notifier], log, NOW) == 0
    notifier.send.assert_not_called()
    assert send_reminders([make(80, 1)], [notifier], log, NOW) == 0
    notifier.send.assert_called_once()
