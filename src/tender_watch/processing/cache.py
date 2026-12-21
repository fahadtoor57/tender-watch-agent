"""Disk cache keyed by file content, so a PDF is never paid for twice."""

import hashlib
import json
import os
from pathlib import Path
from typing import Any


class Cache:
    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def key(self, path: Path, settings: str) -> str:
        digest = hashlib.sha256(Path(path).read_bytes())
        digest.update(settings.encode())
        return digest.hexdigest()

    def get(self, key: str) -> dict[str, Any] | None:
        try:
            data: dict[str, Any] = json.loads(
                (self.directory / f"{key}.json").read_text(encoding="utf-8")
            )
        except (FileNotFoundError, json.JSONDecodeError):
            return None
        return data

    def set(self, key: str, value: dict[str, Any]) -> None:
        target = self.directory / f"{key}.json"
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, target)
