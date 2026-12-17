import json
import logging
from pathlib import Path

from typer.testing import CliRunner

from tender_watch.config import get_settings
from tender_watch.logging_setup import setup_logging
from tender_watch.main import app


def test_settings_load() -> None:
    assert get_settings().app.timezone == "Asia/Karachi"


def test_log_file_is_json(tmp_path: Path) -> None:
    log_file = setup_logging(get_settings().logging, root=tmp_path)
    logging.getLogger("tender_watch.test").info("ٹینڈر")
    assert json.loads(log_file.read_text(encoding="utf-8"))["message"] == "ٹینڈر"


def test_cli_check() -> None:
    result = CliRunner().invoke(app, ["check"])
    assert result.exit_code == 0
    assert "Foundation OK" in result.output
