"""Field-level accuracy, precision, recall and an error log."""

import argparse
from pathlib import Path

from common import FIELDS, PREDICTIONS, norm, pairs, ratio, save


def evaluate(pred_dir: Path) -> dict:
    stats = {f: dict(n=0, ok=0, tp=0, predicted=0, actual=0) for f in FIELDS}
    errors, missing = [], []
    for name, truth, pred in pairs(pred_dir):
        if pred is None:
            missing.append(name)
        got = (pred or {}).get("details", {})
        for f in FIELDS:
            t, p, s = norm(truth.get(f)), norm(got.get(f)), stats[f]
            match = pred is not None and t == p
            s["n"] += 1
            s["ok"] += match
            s["actual"] += t is not None
            s["predicted"] += p is not None
            s["tp"] += match and t is not None
            if not match:
                kind = "invented" if t is None else "missed" if p is None else "wrong"
                errors.append(
                    {
                        "tender": name,
                        "field": f,
                        "type": kind,
                        "expected": truth.get(f),
                        "got": got.get(f),
                    }
                )
    fields = {
        f: {
            "accuracy": ratio(s["ok"], s["n"]),
            "precision": ratio(s["tp"], s["predicted"]),
            "recall": ratio(s["tp"], s["actual"]),
        }
        for f, s in stats.items()
    }
    overall = ratio(sum(s["ok"] for s in stats.values()), sum(s["n"] for s in stats.values()))
    return {
        "overall_accuracy": overall,
        "fields": fields,
        "missing_predictions": missing,
        "errors": errors,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", type=Path, default=PREDICTIONS)
    ap.add_argument("--name", default="extraction")
    args = ap.parse_args()
    save(args.name, evaluate(args.pred))
