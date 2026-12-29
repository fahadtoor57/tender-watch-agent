"""Run the test-alert script with fake settings; nothing leaves the computer."""

import runpy
import smtplib
import sqlite3
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "send_test_alert.py"


def test_script_with_fake_services(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)  # so the real .env and database are not used
    fake = {
        "TELEGRAM_BOT_TOKEN": "fake",
        "TELEGRAM_CHAT_ID": "1",
        "SMTP_HOST": "smtp.invalid",
        "SMTP_PORT": "587",
        "SMTP_USERNAME": "fake",
        "SMTP_PASSWORD": "fake",
        "SMTP_FROM_EMAIL": "a@example.com",
        "NOTIFICATION_EMAIL": "b@example.com",
    }
    for name, value in fake.items():
        monkeypatch.setenv(name, value)

    opened: list[sqlite3.Connection] = []
    real_connect = sqlite3.connect

    def tracking_connect(path: Path) -> sqlite3.Connection:
        opened.append(real_connect(path))
        return opened[-1]

    server = MagicMock()
    with (
        patch("urllib.request.urlopen") as urlopen,
        patch.object(smtplib, "SMTP", return_value=server),
        patch.object(sqlite3, "connect", tracking_connect),
    ):
        runpy.run_path(str(SCRIPT), run_name="__main__")

    urlopen.assert_called_once()
    server.send_message.assert_called_once()
    assert "{'telegram': 1, 'email': 1}" in capsys.readouterr().out
    # Every database connection made by the notification code must be closed.
    assert opened
    for connection in opened:
        with pytest.raises(sqlite3.ProgrammingError):
            connection.execute("SELECT 1")
