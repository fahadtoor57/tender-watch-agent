"""Optional: agency pages (FBR, Finance Division) that list tenders as PDF links."""

from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from tender_watch.collectors.base import BaseCollector
from tender_watch.utils.hashing import sha256_bytes
from tender_watch.utils.text import clean


class AgencyPdfCollector(BaseCollector):
    name = "agency_pdf"

    def parse(self, html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        records = []
        for link in soup.find_all("a", href=True):
            url = urljoin(self.url, str(link["href"]))
            title = clean(link.get_text(" "))
            if ".pdf" in url.lower() and "tender" in f"{title} {url}".lower():
                records.append(
                    {
                        "tender_number": "PDF-" + sha256_bytes(url.encode())[:16],
                        "title": title or url.rsplit("/", 1)[-1],
                        "department": self.config.get("department"),
                        "document_urls": [url],
                    }
                )
        return records
