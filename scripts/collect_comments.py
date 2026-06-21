#!/usr/bin/env python3
"""Collect fitness community comments from public Reddit JSON endpoints."""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comment_filters import normalize_text, should_drop

USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
REDDIT_BASE = "https://old.reddit.com"
SUBREDDITS = ["AdvancedFitness", "Fitness", "naturalbodybuilding", "weightroom", "bodybuilding"]
REQUEST_DELAY = 1.0

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
    }
)


def fetch_json(url: str) -> dict | list:
    response = SESSION.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def extract_comments_from_post(subreddit: str, post_id: str) -> list[str]:
    url = f"{REDDIT_BASE}/r/{subreddit}/comments/{post_id}.json?limit=100"
    payload = fetch_json(url)
    comments: list[str] = []

    def walk(node: dict) -> None:
        body = node.get("body", "")
        if body and body not in ("[deleted]", "[removed]"):
            cleaned = normalize_text(body)
            if not should_drop(cleaned):
                comments.append(cleaned)
        for child in node.get("replies", {}).get("data", {}).get("children", []) or []:
            if child.get("kind") == "t1":
                walk(child["data"])

    for child in payload[1]["data"]["children"]:
        if child.get("kind") == "t1":
            walk(child["data"])
    return comments


def collect_comments(target: int, per_subreddit: int, subreddits: list[str]) -> list[dict]:
    seen: set[str] = set()
    rows: list[dict] = []

    for subreddit in subreddits:
        if len(rows) >= target:
            break

        listing_url = f"{REDDIT_BASE}/r/{subreddit}/hot.json?limit={per_subreddit}"
        listing = fetch_json(listing_url)
        time.sleep(REQUEST_DELAY)

        for post in listing["data"]["children"]:
            if len(rows) >= target:
                break

            post_data = post["data"]
            post_id = post_data["id"]
            title = post_data.get("title", "")
            try:
                comments = extract_comments_from_post(subreddit, post_id)
            except requests.HTTPError:
                continue
            time.sleep(REQUEST_DELAY)

            for comment in comments:
                if comment in seen:
                    continue
                seen.add(comment)
                rows.append(
                    {
                        "text": comment,
                        "label": "",
                        "notes": "",
                        "source": f"reddit/r/{subreddit}",
                        "thread_title": normalize_text(title)[:120],
                    }
                )
                if len(rows) >= target:
                    break

    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    fieldnames = ["text", "label", "notes", "source", "thread_title"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect Reddit fitness comments.")
    parser.add_argument("--target", type=int, default=220, help="Number of comments to collect.")
    parser.add_argument(
        "--per-subreddit",
        type=int,
        default=30,
        help="Number of hot posts to scan per subreddit.",
    )
    parser.add_argument(
        "--subreddit",
        action="append",
        default=[],
        help="Subreddit to scan (repeatable). Defaults to the built-in fitness list.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("labeled_dataset.csv"),
        help="Output CSV path.",
    )
    args = parser.parse_args()

    subreddits = args.subreddit or SUBREDDITS
    rows = collect_comments(args.target, args.per_subreddit, subreddits)
    write_csv(args.output, rows)
    print(f"Wrote {len(rows)} comments to {args.output}")


if __name__ == "__main__":
    main()
