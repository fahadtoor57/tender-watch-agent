import json
from pathlib import Path

ROOT = Path(__file__).parent
TRUTH = ROOT / "ground_truth"
PREDICTIONS = ROOT.parent / "data/samples"
RESULTS = ROOT / "results"
FIELDS = [
    "title",
    "reference_number",
    "organization",
    "city",
    "category",
    "estimated_cost",
    "bid_security",
    "publication_date",
    "submission_deadline",
    "eligibility",
    "document_url",
]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def pairs(pred_dir: Path = PREDICTIONS):
    """Yield (name, truth, prediction or None) for each labelled tender."""
    files = sorted(TRUTH.glob("*.json"))
    if not files:
        raise SystemExit("No labels in evaluation/ground_truth. Label real tenders first.")
    if len(files) < 20:
        print(f"WARNING: only {len(files)} labelled tenders; the target is 20+.")
    for f in files:
        pred = pred_dir / f.name
        yield f.stem, load(f), load(pred) if pred.exists() else None


def norm(value):
    if value in (None, "", []):
        return None
    if isinstance(value, list):
        return sorted(str(norm(v)) for v in value)
    if isinstance(value, (int, float)):
        return float(value)
    return " ".join(str(value).casefold().split())


def ratio(a: int, b: int):
    return round(a / b, 3) if b else None


def save(name: str, data: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    (RESULTS / f"{name}.json").write_text(text, encoding="utf-8")
    print(text)
