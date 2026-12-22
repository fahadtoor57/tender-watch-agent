"""Send one sample digest to check your Telegram and email settings."""

import os
from datetime import datetime, timedelta
from pathlib import Path

from tender_watch.notifications.base import PKT, NotificationError, SentLog, TenderAlert
from tender_watch.notifications.digest_builder import send_daily_digest
from tender_watch.notifications.email_smtp import EmailNotifier
from tender_watch.notifications.telegram import TelegramNotifier

if Path(".env").exists():
    for line in Path(".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))

notifiers = []
for cls in (TelegramNotifier, EmailNotifier):
    try:
        notifiers.append(cls.from_env())
    except NotificationError as exc:
        print(f"Skipping {cls.name}: {exc}")

now = datetime.now(PKT)
sample = TenderAlert(
    f"TEST-{now:%H%M%S}",
    "Sample IT equipment tender (test)",
    "Test Department",
    now + timedelta(days=3),
    90,
    "Test message only",
    "https://example.com",
)
print(send_daily_digest([sample], notifiers, SentLog(), now))
