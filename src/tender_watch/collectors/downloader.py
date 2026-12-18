"""Download tender PDFs once, identified by URL and SHA-256."""

import json
import logging
from pathlib import Path

from tender_watch.collectors.http_client import HttpClient
from tender_watch.utils.hashing import sha256_bytes

log = logging.getLogger(__name__)


class Downloader:
    def __init__(self, client: HttpClient, root: Path = Path("data/raw"), max_mb: int = 25) -> None:
        self.client = client
        self.root = root
        self.max_bytes = max_mb * 1024 * 1024
        self.index_path = root / "index.json"
        self.index: dict[str, str] = (
            json.loads(self.index_path.read_text(encoding="utf-8"))
            if self.index_path.exists()
            else {}
        )

    def download(self, url: str, source: str) -> str | None:
        """Return the file's hash, or None if it is not an acceptable PDF."""
        if url in self.index:
            return self.index[url]
        data = self.client.get(url).content
        if not data.startswith(b"%PDF") or len(data) > self.max_bytes:
            log.warning("Skipped (not a PDF or too large): %s", url)
            return None
        digest = sha256_bytes(data)
        folder = self.root / source
        folder.mkdir(parents=True, exist_ok=True)
        if not any(self.root.glob(f"*/{digest}.pdf")):
            (folder / f"{digest}.pdf").write_bytes(data)
        self.index[url] = digest
        self.index_path.write_text(json.dumps(self.index, indent=2), encoding="utf-8")
        return digest
