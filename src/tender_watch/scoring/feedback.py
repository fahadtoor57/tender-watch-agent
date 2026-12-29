"""Useful / not useful feedback adjusts scores by sector."""

import json
from pathlib import Path
from typing import Any

STEP = 3
LIMIT = 10


class FeedbackStore:
    def __init__(self, path: str | Path = "data/feedback.json") -> None:
        self.path = Path(path)
        self.votes: dict[str, dict[str, Any]] = {}
        if self.path.exists():
            self.votes = json.loads(self.path.read_text(encoding="utf-8"))

    def record(self, tender_number: str, sector: str, useful: bool) -> None:
        """The latest vote for a tender replaces the earlier one."""
        self.votes[tender_number] = {"sector": sector.lower(), "useful": useful}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.votes, indent=2), encoding="utf-8")

    def adjustment(self, sector: str | None) -> int:
        if not sector:
            return 0
        net = sum(
            1 if v["useful"] else -1 for v in self.votes.values() if v["sector"] == sector.lower()
        )
        return max(-LIMIT, min(LIMIT, net * STEP))
