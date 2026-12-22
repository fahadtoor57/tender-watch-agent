"""Shared types: tender alert, notifier interface and sent-message log."""

from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

PKT = timezone(timedelta(hours=5), "PKT")


def to_pkt(value: datetime) -> datetime:
    """Naive datetimes are treated as Pakistan time."""
    return value.replace(tzinfo=PKT) if value.tzinfo is None else value.astimezone(PKT)


@dataclass(frozen=True)
class TenderAlert:
    tender_number: str
    title: str
    organization: str
    deadline: datetime
    score: int
    reason: str
    url: str


class NotificationError(RuntimeError):
    """Raised when a message cannot be delivered."""


class Notifier(ABC):
    name: str

    @abstractmethod
    def send(self, subject: str, body: str) -> None:
        """Deliver one message or raise NotificationError."""


class SentLog:
    """Remembers what was sent, so nobody gets the same alert twice."""

    def __init__(self, path: str | Path = "data/notifications.db") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS sent (key TEXT PRIMARY KEY, sent_at TEXT)")

    def was_sent(self, key: str) -> bool:
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT 1 FROM sent WHERE key = ?", (key,)).fetchone() is not None

    def mark_sent(self, key: str) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT OR IGNORE INTO sent VALUES (?, ?)", (key, datetime.now(PKT).isoformat())
            )
