#!/usr/bin/env python3
"""Harvest likely `evidence_based` comments from YouTube videos.

This does NOT produce ground-truth labels. It pulls comments from one or more
videos, asks Groq to pre-label each (using the same taxonomy as prelabel.py),
and keeps only the ones the model flags as `evidence_based`. The output is a
review queue: every row's `final_label` is left blank for YOU to confirm or
correct. Skimming defeats the purpose -- read each one (planning.md sec 7.2).

Usage:
  export YOUTUBE_API_KEY=...   GROQ_API_KEY=...
  python scripts/collect_evidence_candidates.py \
      --video-id https://www.youtube.com/watch?v=XXXX \
      --output evidence_candidates.csv

  # multiple videos via a file (one URL/ID per line):
  python scripts/collect_evidence_candidates.py --videos-file ev_videos.txt
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_youtube import get_video_comments, load_lines, parse_video_ref
from prelabel import classify_comment

TARGET_LABEL = "evidence_based"


def classify_with_retry(api_key: str, text: str, delay: float, max_retries: int = 5):
    """Call Groq, backing off on 429 rate limits."""
    wait = delay
    for attempt in range(max_retries):
        try:
            return classify_comment(api_key, text)
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status == 429 and attempt < max_retries - 1:
                time.sleep(wait)
                wait = min(wait * 2, 30)  # exponential backoff, capped
                continue
            return "", f"error: {exc}"
        except Exception as exc:  # noqa: BLE001 - keep the batch alive
            return "", f"error: {exc}"
    return "", "error: exhausted retries"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Harvest likely evidence_based YouTube comments for review."
    )
    parser.add_argument("--video-id", action="append", default=[], help="Video ID or URL.")
    parser.add_argument("--videos-file", type=Path, help="File with one video ID/URL per line.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("evidence_candidates.csv"),
        help="Output CSV (review queue).",
    )
    parser.add_argument("--target", type=int, default=40, help="Stop after this many candidates.")
    parser.add_argument("--delay", type=float, default=1.0, help="Base delay between Groq calls.")
    parser.add_argument(
        "--keep-all",
        action="store_true",
        help="Keep every comment with its prelabel, not just evidence_based ones.",
    )
    args = parser.parse_args()

    yt_key = os.environ.get("YOUTUBE_API_KEY")
    groq_key = os.environ.get("GROQ_API_KEY")
    if not yt_key:
        raise SystemExit("Set YOUTUBE_API_KEY first.")
    if not groq_key:
        raise SystemExit("Set GROQ_API_KEY first.")

    # Gather video IDs.
    video_ids: list[str] = []
    seen_vid: set[str] = set()
    for ref in args.video_id:
        vid = parse_video_ref(ref)
        if vid and vid not in seen_vid:
            seen_vid.add(vid)
            video_ids.append(vid)
    if args.videos_file:
        for line in load_lines(args.videos_file):
            vid = parse_video_ref(line)
            if vid and vid not in seen_vid:
                seen_vid.add(vid)
                video_ids.append(vid)
    if not video_ids:
        raise SystemExit("No videos. Pass --video-id or --videos-file.")

    seen_text: set[str] = set()
    candidates: list[dict] = []
    scanned = 0

    for vid in video_ids:
        if len(candidates) >= args.target:
            break
        try:
            comments = get_video_comments(yt_key, vid)
        except requests.HTTPError as exc:
            print(f"Skipping video {vid}: {exc}")
            continue

        for text in comments:
            if len(candidates) >= args.target:
                break
            if text in seen_text:
                continue
            seen_text.add(text)
            scanned += 1

            label, reason = classify_with_retry(groq_key, text, args.delay)
            keep = args.keep_all or label == TARGET_LABEL
            flag = "*" if label == TARGET_LABEL else " "
            print(f"[{scanned}] {flag} {label or 'ERR':17} | {text[:70]}")
            if keep:
                candidates.append(
                    {
                        "text": text,
                        "label": "",          # blank -> you fill after review
                        "notes": reason,
                        "ai_prelabel": label,
                        "final_label": "",    # blank -> you fill after review
                        "source": f"youtube/{vid}",
                    }
                )
            time.sleep(args.delay)

    fieldnames = ["text", "label", "notes", "ai_prelabel", "final_label", "source"]
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(candidates)

    n_ev = sum(1 for r in candidates if r["ai_prelabel"] == TARGET_LABEL)
    print(
        f"\nScanned {scanned} comments across {len(video_ids)} video(s). "
        f"Wrote {len(candidates)} rows to {args.output} "
        f"({n_ev} flagged evidence_based)."
    )
    print("REMINDER: review every row and set `final_label` yourself before merging.")


if __name__ == "__main__":
    main()
