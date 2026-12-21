"""Read the text layer of a PDF, page by page."""

import io
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def read_pages(path: Path) -> list[str]:
    return [page.extract_text() or "" for page in PdfReader(path).pages]


def single_page_pdf(path: Path, index: int) -> bytes:
    """Return one page as its own PDF, so only that page is sent to OCR."""
    writer = PdfWriter()
    writer.add_page(PdfReader(path).pages[index])
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()
