"""Decide, per page, whether the text layer is usable or OCR is needed."""
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

from .cache import Cache
from .cleaner import clean
from .datalab_client import DatalabClient
from .pdf_reader import read_pages, single_page_pdf

VERSION = "1"  # bump when routing or cleaning rules change


class OCRClient(Protocol):
    """Anything with a mode and an ocr() method, including the test's fake client."""
    mode: str

    def ocr(self, pdf: bytes) -> str: ...


@dataclass
class DocumentResult:
    pages: list[str]
    methods: list[str]  # "text" or "ocr", one per page

    @property
    def text(self) -> str:
        return "\n\n".join(self.pages)


def needs_ocr(text: str, min_chars: int = 30) -> bool:
    chars = [c for c in text if not c.isspace()]
    if len(chars) < min_chars:
        return True
    broken = sum(c == "\ufffd" or "\ue000" <= c <= "\uf8ff" for c in chars)
    # Arabic presentation forms often mean Urdu extracted in the wrong order.
    shaped = sum("\ufb50" <= c <= "\ufdff" or "\ufe70" <= c <= "\ufefc" for c in chars)
    return broken / len(chars) > 0.05 or shaped / len(chars) > 0.20


class OCRRouter:
    def __init__(self, client: OCRClient | None = None,
                 cache_dir: Path = Path(".cache/ocr")):
        self.client: OCRClient = client or DatalabClient()
        self.cache = Cache(cache_dir)

    def process(self, path: Path) -> DocumentResult:
        path = Path(path)
        key = self.cache.key(path, f"{VERSION}:{self.client.mode}")
        if cached := self.cache.get(key):
            return DocumentResult(**cached)

        pages, methods = [], []
        for index, text in enumerate(read_pages(path)):
            method = "text"
            if needs_ocr(text):
                text, method = self.client.ocr(single_page_pdf(path, index)), "ocr"
            pages.append(clean(text))
            methods.append(method)

        result = DocumentResult(pages, methods)
        self.cache.set(key, asdict(result))
        return result