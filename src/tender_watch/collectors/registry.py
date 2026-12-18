"""Register collectors and run the enabled ones."""

import json
import logging
import sys
from dataclasses import asdict
from pathlib import Path

import yaml

from tender_watch.collectors.agency_pdf import AgencyPdfCollector
from tender_watch.collectors.base import BaseCollector, TenderListItem
from tender_watch.collectors.downloader import Downloader
from tender_watch.collectors.epads import EpadsCollector
from tender_watch.collectors.http_client import HttpClient
from tender_watch.collectors.kppra import KppraCollector
from tender_watch.collectors.punjab_eproc import PunjabEprocCollector

log = logging.getLogger(__name__)

COLLECTORS: dict[str, type[BaseCollector]] = {
    c.name: c for c in (EpadsCollector, PunjabEprocCollector, KppraCollector, AgencyPdfCollector)
}


def run(config_path: str = "config/sources.yaml", doc_limit: int = 3) -> list[TenderListItem]:
    config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))["sources"]
    client = HttpClient()
    downloader = Downloader(client)
    results: list[TenderListItem] = []
    for name, settings in config.items():
        if not settings.get("enabled"):
            continue
        try:
            collector = COLLECTORS[name](settings, client)
            items = collector.collect()
        except Exception:
            log.exception("Source %s failed", name)
            continue
        log.info("%s: %d tenders", name, len(items))
        for item in items[:doc_limit]:
            try:
                item.document_urls = collector.document_links(item)
                for url in item.document_urls:
                    downloader.download(url, name)
            except Exception:
                log.exception("Documents failed for %s", item.tender_number)
        results.extend(items)

    out = Path("data/samples/collected.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps([asdict(i) for i in results], indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    print(f"Collected {len(run(doc_limit=limit))} tenders -> data/samples/collected.json")
