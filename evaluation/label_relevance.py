"""Label tenders one at a time. Progress is saved after every answer."""

import csv
import webbrowser

from common import ROOT

PATH = ROOT / "relevance_review.csv"


def main() -> None:
    with PATH.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for number, row in enumerate(rows, start=1):
        if row["relevant"].strip():
            continue
        print(f"\n[{number}/{len(rows)}] {row['title']}\n{row['department']}")
        answer = ""
        while answer not in ("y", "n", "q"):
            answer = input("y = relevant, n = not, o = open page, q = quit: ").strip().lower()
            if answer == "o":
                webbrowser.open(row["detail_url"])
        if answer == "q":
            break
        row["relevant"] = "yes" if answer == "y" else "no"
        with PATH.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
