"""Compare human labels in relevance_review.csv with the latest stored scores."""

import csv
import sqlite3
from contextlib import closing

from common import ROOT, ratio, save

THRESHOLD = 60
LABELS = {"yes": True, "no": False}
QUERY = """
SELECT t.external_id, s.score FROM tenders t
JOIN tender_scores s ON s.tender_id = t.id
ORDER BY s.created_at, s.id
"""


def main() -> None:
    with (ROOT / "relevance_review.csv").open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    rows = [r for r in rows if r["relevant"].strip().lower() in LABELS]
    if len(rows) < 20:
        raise SystemExit(f"Only {len(rows)} labelled; need at least 20.")

    db = ROOT.parent / "data/tenders.db"
    with closing(sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)) as con:
        scores = dict(con.execute(QUERY).fetchall())  # later rows replace earlier ones
        runs = dict(con.execute("SELECT status, COUNT(*) FROM pipeline_runs GROUP BY status"))

    pairs, missing = [], []
    for row in rows:
        number = row["tender_number"].strip()
        if number in scores:
            pairs.append((LABELS[row["relevant"].strip().lower()], scores[number], number))
        else:
            missing.append(number)

    tp = sum(r and s >= THRESHOLD for r, s, _ in pairs)
    top = sorted(pairs, key=lambda p: p[1], reverse=True)[:10]
    save(
        "scoring",
        {
            "labelled": len(rows),
            "evaluated": len(pairs),
            "without_score": missing,
            "relevant_by_human": sum(r for r, _, _ in pairs),
            "threshold": THRESHOLD,
            "precision": ratio(tp, sum(s >= THRESHOLD for _, s, _ in pairs)),
            "recall": ratio(tp, sum(r for r, _, _ in pairs)),
            "precision_at_10": ratio(sum(r for r, _, _ in top), len(top)),
            "false_positives": [n for r, s, n in pairs if s >= THRESHOLD and not r],
            "false_negatives": [n for r, s, n in pairs if s < THRESHOLD and r],
            "pipeline_runs_by_status": runs,
        },
    )


if __name__ == "__main__":
    main()
