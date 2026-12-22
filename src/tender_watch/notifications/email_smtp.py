"""SMTP email notifier."""

from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage

from .base import NotificationError, Notifier


class EmailNotifier(Notifier):
    name = "email"

    def __init__(
        self, host: str, port: int, username: str, password: str, sender: str, recipient: str
    ) -> None:
        if not all([host, sender, recipient]):
            raise NotificationError("SMTP_HOST, SMTP_FROM_EMAIL, NOTIFICATION_EMAIL are required")
        self.host, self.port = host, port
        self.username, self._password = username, password
        self.sender, self.recipient = sender, recipient

    @classmethod
    def from_env(cls) -> EmailNotifier:
        return cls(
            os.getenv("SMTP_HOST", ""),
            int(os.getenv("SMTP_PORT") or 587),
            os.getenv("SMTP_USERNAME", ""),
            os.getenv("SMTP_PASSWORD", ""),
            os.getenv("SMTP_FROM_EMAIL", ""),
            os.getenv("NOTIFICATION_EMAIL", ""),
        )

    def send(self, subject: str, body: str) -> None:
        message = EmailMessage()
        message["Subject"], message["From"], message["To"] = subject, self.sender, self.recipient
        message.set_content(body)
        context = ssl.create_default_context()
        try:
            if self.port == 465:
                server: smtplib.SMTP = smtplib.SMTP_SSL(
                    self.host, self.port, timeout=30, context=context
                )
            else:
                server = smtplib.SMTP(self.host, self.port, timeout=30)
            with server:
                if self.port != 465:
                    server.starttls(context=context)
                if self.username:
                    server.login(self.username, self._password)
                server.send_message(message)
        except (smtplib.SMTPException, OSError) as exc:
            raise NotificationError(f"Email send failed: {exc}") from exc
