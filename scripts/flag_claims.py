#!/usr/bin/env python3
"""Flag CSV rows as likely_claim, likely_offtopic, or review before annotation."""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comment_filters import review_flag


def flag_rows(rows: list[dict]) -> list[dict]:
    flagged = []
    for row in rows:
        text = (row.get("text") or "").strip()
        flag, reason = review_flag(text)
        flagged.append(
            {
                **row,
                "review_flag": flag,
                "review_reason": reason,
            }
        )
    return flagged


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Add review_flag and review_reason columns to a comment CSV."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("labeled_dataset.csv"),
        help="Input CSV (must have a text column).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("labeled_dataset_flagged.csv"),
        help="Output CSV with review_flag and review_reason columns.",
    )
    args = parser.parse_args()

    with args.input.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    if not rows or "text" not in rows[0]:
        raise SystemExit("Input CSV must include a text column.")

    flagged = flag_rows(rows)
    fieldnames = list(rows[0].keys())
    for extra in ("review_flag", "review_reason"):
        if extra not in fieldnames:
            fieldnames.append(extra)

    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(flagged)

    counts = Counter(row["review_flag"] for row in flagged)
    print(f"Wrote {len(flagged)} rows to {args.output}")
    print("Flag counts:")
    for name in ("likely_offtopic", "review", "likely_claim"):
        print(f"  {name}: {counts.get(name, 0)}")
    print("\nSort by review_flag in Sheets: delete likely_offtopic first, then review each review row.")


if __name__ == "__main__":
    main()
