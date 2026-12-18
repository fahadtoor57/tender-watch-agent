"""Federal PPRA active tenders (epms.ppra.gov.pk)."""

import re
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from tender_watch.collectors.base import BaseCollector, TenderListItem
from tender_watch.utils.dates import DATE_RE
from tender_watch.utils.text import clean

NUMBER_RE = re.compile(r"\b[A-Z]{2}\d{8,}[A-Z]\b")
ORG_RE = re.compile(r"Organization\s+(.*?)\s+Tender Type")


class EpadsCollector(BaseCollector):
    name = "epads"

    def page_urls(self) -> list[str]:
        pages = int(self.config.get("max_pages", 1))
        return [f"{self.url}?page={n}" for n in range(1, pages + 1)]

    def parse(self, html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        records = []
        for row in soup.find_all("tr"):
            cells = row.find_all("td", recursive=False)
            texts = [clean(c.get_text(" ")) for c in cells]
            index = next(
                (i for i, t in enumerate(texts) if NUMBER_RE.match(t) and len(t) < 45), None
            )
            if index is None or index + 1 >= len(cells):
                continue
            number = NUMBER_RE.match(texts[index]).group(0)  # type: ignore[union-attr]
            details: Tag = cells[index + 1]
            bold = details.find(["strong", "b"])
            dates = [m for t in texts[index + 2 :] for m in DATE_RE.findall(t)]
            link = row.select_one('a[href*="tender-details"]')

            extra = row.find_next_sibling("tr")
            extra_text = clean(extra.get_text(" ")) if extra else ""
            org = ORG_RE.search(extra_text)

            default_url = f"/public/tenders/tender-details/{number}"
            records.append(
                {
                    "tender_number": number,
                    "title": (bold or details).get_text(" "),
                    "department": org.group(1) if org else None,
                    "published": dates[0] if dates else None,
                    "closing": dates[1] if len(dates) > 1 else None,
                    "detail_url": str(link["href"]) if link else default_url,
                }
            )
        return records

    def document_links(self, item: TenderListItem) -> list[str]:
        """Documents are linked from the detail page as /pdf?file=..."""
        if not item.detail_url:
            return []
        soup = BeautifulSoup(self.fetch(item.detail_url), "html.parser")
        links = soup.select('a[href*="pdf?file="]')
        return [urljoin(item.detail_url, str(a["href"])) for a in links]
