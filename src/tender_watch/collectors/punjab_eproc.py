"""Punjab e-procurement listing. Columns are matched by header text (see sources.yaml).

NOTE: not verified against the live portal. Only the first page is read.
"""

from typing import Any

from bs4 import BeautifulSoup

from tender_watch.collectors.base import BaseCollector
from tender_watch.utils.hashing import sha256_bytes
from tender_watch.utils.text import clean


class PunjabEprocCollector(BaseCollector):
    name = "punjab_eproc"

    def parse(self, html: str) -> list[dict[str, Any]]:
        columns: dict[str, list[str]] = self.config["columns"]
        soup = BeautifulSoup(html, "html.parser")
        for table in soup.find_all("table"):
            rows = table.find_all("tr")
            if not rows:
                continue
            headers = [clean(c.get_text(" ")).lower() for c in rows[0].find_all(["th", "td"])]
            index = {
                key: i
                for key, names in columns.items()
                for i, header in enumerate(headers)
                if header in [n.lower() for n in names]
            }
            if "title" not in index or "closing" not in index:
                continue
            records = []
            for row in rows[1:]:
                cells = row.find_all("td", recursive=False)
                if len(cells) <= max(index.values()):
                    continue
                record: dict[str, Any] = {
                    k: clean(cells[i].get_text(" ")) for k, i in index.items()
                }
                links = [str(a["href"]) for a in row.find_all("a", href=True)]
                links = [u for u in links if not u.lower().startswith(("javascript:", "#"))]
                record["document_urls"] = [u for u in links if ".pdf" in u.lower()]
                record["detail_url"] = links[0] if links else None
                if not record.get("tender_number"):
                    key = f"{record['title']}|{record.get('department')}|{record['closing']}"
                    record["tender_number"] = "GEN-" + sha256_bytes(key.encode())[:16]
                records.append(record)
            return records
        return []
