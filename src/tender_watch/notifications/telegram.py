"""Telegram Bot API notifier (standard library only)."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

from .base import NotificationError, Notifier

MAX_LENGTH = 4096


def split_message(text: str, limit: int = MAX_LENGTH) -> list[str]:
    """Split long text, preferring blank lines between tenders."""
    parts: list[str] = []
    while len(text) > limit:
        cut = text.rfind("\n\n", 0, limit)
        cut = cut if cut > 0 else limit
        parts.append(text[:cut])
        text = text[cut:].lstrip("\n")
    return [*parts, text]


class TelegramNotifier(Notifier):
    name = "telegram"

    def __init__(self, token: str, chat_id: str, retries: int = 3) -> None:
        if not token or not chat_id:
            raise NotificationError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required")
        self._token = token
        self._chat_id = chat_id
        self._retries = retries

    @classmethod
    def from_env(cls) -> TelegramNotifier:
        return cls(os.getenv("TELEGRAM_BOT_TOKEN", ""), os.getenv("TELEGRAM_CHAT_ID", ""))

    def send(self, subject: str, body: str) -> None:
        for part in split_message(f"{subject}\n\n{body}"):
            self._post(part)

    def _post(self, text: str) -> None:
        payload = {"chat_id": self._chat_id, "text": text, "disable_web_page_preview": True}
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{self._token}/sendMessage",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        error = "unknown error"
        for attempt in range(1, self._retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=20):
                    return
            except urllib.error.HTTPError as exc:
                error = f"HTTP {exc.code}"
                if exc.code != 429 and exc.code < 500:
                    break  # wrong token or chat id: retrying will not help
            except (urllib.error.URLError, TimeoutError) as exc:
                error = str(getattr(exc, "reason", exc))
            if attempt < self._retries:
                time.sleep(2**attempt)
        # The URL contains the token, so it is never put in the error message.
        raise NotificationError(f"Telegram send failed: {error}")
