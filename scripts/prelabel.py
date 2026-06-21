#!/usr/bin/env python3
"""Suggest labels for unlabeled comments using Groq."""

from __future__ import annotations

import argparse
import csv
import json
import os
import time
from pathlib import Path

import requests

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"
LABELS = ["evidence_based", "anecdote", "unsupported_claim"]

SYSTEM_PROMPT = """You classify fitness community comments by reasoning type.

Labels (pick exactly one):
- evidence_based: supports a claim with a study, physiological mechanism, or specific numbers/programming logic that would still hold if opinion framing were removed.
- anecdote: supports a point with personal experience scoped to the poster, with no general mechanism.
- unsupported_claim: a confident generalized claim stated as fact with no evidence, source, or mechanism.

Edge rules:
1. If a personal result is generalized into a rule for everyone, label unsupported_claim.
2. If evidence is vague, cherry-picked, or decorative, label unsupported_claim.
3. Do not judge whether the advice is correct. Only classify reasoning type.

Respond with JSON only: {"label": "<one label>", "reason": "<one short sentence>"}
"""


def classify_comment(api_key: str, text: str) -> tuple[str, str]:
    response = requests.post(
        GROQ_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        },
        timeout=60,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    label = parsed.get("label", "").strip()
    reason = parsed.get("reason", "").strip()
    if label not in LABELS:
        raise ValueError(f"Unexpected label: {label}")
    return label, reason


def main() -> None:
    parser = argparse.ArgumentParser(description="Pre-label comments with Groq.")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("labeled_dataset.csv"),
        help="Input CSV with text column.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("labeled_dataset_with_prelabels.csv"),
        help="Output CSV with ai_prelabel and final_label columns.",
    )
    parser.add_argument("--delay", type=float, default=0.5, help="Delay between API calls.")
    args = parser.parse_args()

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("Set GROQ_API_KEY before running prelabel.py")

    with args.input.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    output_rows = []
    for index, row in enumerate(rows, start=1):
        text = row.get("text", "").strip()
        existing_label = row.get("label", "").strip()
        if existing_label:
            output_rows.append(row)
            continue
        if not text:
            continue

        try:
            ai_label, reason = classify_comment(api_key, text)
        except Exception as exc:  # noqa: BLE001 - keep batch running
            ai_label, reason = "", f"error: {exc}"

        output_rows.append(
            {
                **row,
                "ai_prelabel": ai_label,
                "final_label": existing_label,
                "label": existing_label,
                "notes": row.get("notes", "") or reason,
            }
        )
        print(f"[{index}/{len(rows)}] {ai_label}")
        time.sleep(args.delay)

    fieldnames = list(output_rows[0].keys()) if output_rows else ["text", "label", "notes"]
    for extra in ("ai_prelabel", "final_label", "source", "thread_title"):
        if extra not in fieldnames:
            fieldnames.append(extra)

    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"Wrote {len(output_rows)} rows to {args.output}")


if __name__ == "__main__":
    main()
