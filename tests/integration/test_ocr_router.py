import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from tender_watch.processing import OCRRouter

PDFS = Path(__file__).resolve().parents[1] / "fixtures" / "pdfs"


class FakeClient:
    """Stands in for Datalab, so the tests cost nothing."""

    mode = "fake"

    def __init__(self):
        self.calls = 0

    def ocr(self, pdf):
        self.calls += 1
        return "OCR   output"


@pytest.mark.parametrize(
    "name, method",
    [
        ("text_sample.pdf", "text"),
        ("scanned_sample.pdf", "ocr"),
        ("urdu_sample.pdf", "ocr"),
    ],
)
def test_routing(tmp_path, name, method):
    result = OCRRouter(FakeClient(), tmp_path).process(PDFS / name)
    assert result.methods == [method]
    assert result.text


def test_second_run_uses_cache(tmp_path):
    client = FakeClient()
    router = OCRRouter(client, tmp_path)
    first = router.process(PDFS / "scanned_sample.pdf")
    assert router.process(PDFS / "scanned_sample.pdf") == first
    assert client.calls == 1


@pytest.mark.skipif(not os.getenv("RUN_LIVE_OCR"), reason="costs API credits")
def test_live_urdu(tmp_path):
    result = OCRRouter(cache_dir=tmp_path).process(PDFS / "urdu_sample.pdf")
    assert any("\u0600" <= c <= "\u06ff" for c in result.text)
