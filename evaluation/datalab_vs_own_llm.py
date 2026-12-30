"""Score both approaches on the same labelled files (needs 5 or more).

Put Datalab JSON-schema outputs in data/datalab_extract/<same name>.json,
shaped like your samples: {"details": {...}}.
"""

from common import FIELDS, PREDICTIONS, ROOT, TRUTH, load, norm, ratio, save

DATALAB = ROOT.parent / "data/datalab_extract"


def main() -> None:
    names = [
        p.name
        for p in sorted(DATALAB.glob("*.json"))
        if (TRUTH / p.name).exists() and (PREDICTIONS / p.name).exists()
    ]
    if len(names) < 5:
        raise SystemExit(f"Need 5 files present in all three folders, found {len(names)}.")
    out: dict[str, object] = {"files": names}
    for label, folder in (("own_llm", PREDICTIONS), ("datalab", DATALAB)):
        ok = sum(
            norm(load(TRUTH / n).get(f)) == norm(load(folder / n)["details"].get(f))
            for n in names
            for f in FIELDS
        )
        out[f"{label}_accuracy"] = ratio(ok, len(names) * len(FIELDS))
    save("datalab_vs_own_llm", out)


if __name__ == "__main__":
    main()
