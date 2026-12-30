"""Compare Datalab modes. Results are cached so a file is never paid for twice."""

import hashlib
import os
import sys
import time
from pathlib import Path

import requests
from common import RESULTS, load, save

URL = "https://www.datalab.to/api/v1/marker"


def convert(pdf: Path, mode: str) -> dict:
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()[:16]
    cache = RESULTS / f"ocr_{digest}_{mode}.json"
    if cache.exists():
        return load(cache)
    headers = {"X-API-Key": os.environ["DATALAB_API_KEY"]}
    start = time.time()
    with pdf.open("rb") as fh:
        r = requests.post(
            URL,
            headers=headers,
            timeout=60,
            files={"file": (pdf.name, fh, "application/pdf")},
            data={"mode": mode, "output_format": "markdown"},
        )
    r.raise_for_status()
    request_id = r.json()["request_id"]
    for _ in range(100):
        time.sleep(3)
        r = requests.get(f"{URL}/{request_id}", headers=headers, timeout=60)
        r.raise_for_status()
        body = r.json()
        if body["status"] != "processing":
            break
    else:
        raise TimeoutError("Datalab did not finish in time")
    if body["status"] != "complete" or not body.get("success", True):
        raise RuntimeError(body.get("error") or body["status"])
    text = body.get("markdown") or ""
    result = {"chars": len(text), "seconds": round(time.time() - start, 1), "markdown": text}
    save(cache.stem, result)
    return result


if __name__ == "__main__":
    files = sorted(Path(sys.argv[1]).glob("*.pdf"))
    if not files:
        raise SystemExit("No PDFs found. Pass a folder of scanned notices.")
    rows, failures = [], 0
    for pdf in files:
        for mode in ("fast", "balanced", "accurate"):
            try:
                res = convert(pdf, mode)
                failures += res["chars"] == 0
                rows.append(
                    {
                        "file": pdf.name,
                        "mode": mode,
                        "chars": res["chars"],
                        "seconds": res["seconds"],
                    }
                )
            except (requests.RequestException, RuntimeError, TimeoutError) as exc:
                failures += 1
                rows.append({"file": pdf.name, "mode": mode, "error": str(exc)})
    save("ocr_comparison", {"failure_rate": round(failures / len(rows), 3), "runs": rows})
