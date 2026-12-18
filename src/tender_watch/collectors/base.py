"""Common collector interface: fetch() -> parse() -> normalize()."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin

from tender_watch.collectors.http_client import HttpClient
from tender_watch.utils.dates import parse_date
from tender_watch.utils.text import clean, detect_language

log = logging.getLogger(__name__)


@dataclass
class TenderListItem:
    source: str
    tender_number: str
    title: str
    department: str | None = None
    published_at: str | None = None
    closing_at: str | None = None
    detail_url: str | None = None
    document_urls: list[str] = field(default_factory=list)
    language: str = "en"


class BaseCollector(ABC):
    name = "base"

    def __init__(self, config: dict[str, Any], client: HttpClient) -> None:
        self.config = config
        self.client = client
        self.url: str = config["url"]

    def page_urls(self) -> list[str]:
        return [self.url]

    def fetch(self, url: str) -> str:
        text: str = self.client.get(url).text
        return text

    @abstractmethod
    def parse(self, html: str) -> list[dict[str, Any]]:
        """Return raw records from one listing page."""

    def normalize(self, raw: dict[str, Any]) -> TenderListItem:
        title = clean(raw.get("title"))
        link = raw.get("detail_url")
        return TenderListItem(
            source=self.name,
            tender_number=clean(raw.get("tender_number")),
            title=title,
            department=clean(raw.get("department")) or None,
            published_at=parse_date(raw.get("published")),
            closing_at=parse_date(raw.get("closing")),
            detail_url=urljoin(self.url, link) if link else None,
            document_urls=[urljoin(self.url, u) for u in raw.get("document_urls", [])],
            language=detect_language(title),
        )

    def document_links(self, item: TenderListItem) -> list[str]:
        return item.document_urls

    def collect(self) -> list[TenderListItem]:
        items: dict[str, TenderListItem] = {}
        for url in self.page_urls():
            records = self.parse(self.fetch(url))
            if not records:
                log.warning("%s: no records at %s (page layout may differ)", self.name, url)
                break
            for raw in records:
                item = self.normalize(raw)
                if item.tender_number and item.title:
                    items.setdefault(item.tender_number, item)
        return list(items.values())
