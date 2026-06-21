#!/usr/bin/env python3
"""Collect fitness YouTube comments via YouTube Data API v3."""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comment_filters import normalize_text, should_drop

API_BASE = "https://www.googleapis.com/youtube/v3"
REQUEST_DELAY = 0.2

VIDEO_ID_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})"
)
CHANNEL_ID_RE = re.compile(r"youtube\.com/channel/([\w-]{24})")


def parse_video_ref(value: str) -> str:
    value = value.strip()
    if not value or value.startswith("#"):
        return ""
    match = VIDEO_ID_RE.search(value)
    if match:
        return match.group(1)
    if re.fullmatch(r"[\w-]{11}", value):
        return value
    return ""


def parse_channel_ref(value: str) -> str:
    value = value.strip()
    if not value or value.startswith("#"):
        return ""
    match = CHANNEL_ID_RE.search(value)
    if match:
        return match.group(1)
    if value.startswith("UC") and len(value) == 24:
        return value
    return ""


def api_get(endpoint: str, api_key: str, params: dict) -> dict:
    response = requests.get(
        f"{API_BASE}/{endpoint}",
        params={**params, "key": api_key},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def load_lines(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]


def get_uploads_playlist_id(api_key: str, channel_id: str) -> str:
    payload = api_get(
        "channels",
        api_key,
        {"part": "contentDetails", "id": channel_id},
    )
    items = payload.get("items", [])
    if not items:
        raise ValueError(f"No channel found for id: {channel_id}")
    return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]


def get_channel_video_ids(
    api_key: str,
    channel_id: str,
    max_videos: int,
) -> list[tuple[str, str]]:
    uploads_id = get_uploads_playlist_id(api_key, channel_id)
    time.sleep(REQUEST_DELAY)

    video_refs: list[tuple[str, str]] = []
    page_token = ""
    while len(video_refs) < max_videos:
        params = {
            "part": "snippet",
            "playlistId": uploads_id,
            "maxResults": min(50, max_videos - len(video_refs)),
        }
        if page_token:
            params["pageToken"] = page_token

        payload = api_get("playlistItems", api_key, params)
        for item in payload.get("items", []):
            snippet = item["snippet"]
            video_id = snippet["resourceId"]["videoId"]
            title = normalize_text(snippet.get("title", ""))
            video_refs.append((video_id, title))
            if len(video_refs) >= max_videos:
                break

        page_token = payload.get("nextPageToken", "")
        if not page_token:
            break
        time.sleep(REQUEST_DELAY)

    return video_refs


def extract_comment_texts(item: dict) -> list[str]:
    texts: list[str] = []
    top = item["snippet"]["topLevelComment"]["snippet"]
    top_text = normalize_text(top.get("textDisplay", ""))
    if top_text:
        texts.append(top_text)

    replies = item.get("replies", {}).get("comments", [])
    for reply in replies:
        reply_text = normalize_text(reply["snippet"].get("textDisplay", ""))
        if reply_text:
            texts.append(reply_text)
    return texts


def get_video_comments(api_key: str, video_id: str) -> list[str]:
    comments: list[str] = []
    page_token = ""

    while True:
        params = {
            "part": "snippet,replies",
            "videoId": video_id,
            "maxResults": 100,
            "textFormat": "plainText",
            "order": "relevance",
        }
        if page_token:
            params["pageToken"] = page_token

        try:
            payload = api_get("commentThreads", api_key, params)
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 403:
                # Comments disabled on this video.
                return comments
            raise

        for item in payload.get("items", []):
            for text in extract_comment_texts(item):
                if not should_drop(text):
                    comments.append(text)

        page_token = payload.get("nextPageToken", "")
        if not page_token:
            break
        time.sleep(REQUEST_DELAY)

    return comments


def collect_comments(
    api_key: str,
    video_refs: list[tuple[str, str]],
    target: int,
) -> list[dict]:
    seen: set[str] = set()
    rows: list[dict] = []

    for video_id, title in video_refs:
        if len(rows) >= target:
            break

        try:
            comments = get_video_comments(api_key, video_id)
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
                    "source": f"youtube/{video_id}",
                    "thread_title": title[:120],
                }
            )
            if len(rows) >= target:
                break

    return rows


def write_csv(path: Path, rows: list[dict], append: bool) -> None:
    fieldnames = ["text", "label", "notes", "source", "thread_title"]
    exists = path.exists() and path.stat().st_size > 0

    mode = "a" if append and exists else "w"
    with path.open(mode, newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        if mode == "w" or not exists:
            writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect YouTube fitness comments.")
    parser.add_argument("--video-id", action="append", default=[], help="Video ID or URL.")
    parser.add_argument(
        "--videos-file",
        type=Path,
        help="File with one video ID or URL per line.",
    )
    parser.add_argument("--channel-id", action="append", default=[], help="Channel ID or URL.")
    parser.add_argument(
        "--channels-file",
        type=Path,
        help="File with one channel ID or URL per line.",
    )
    parser.add_argument(
        "--max-videos-per-channel",
        type=int,
        default=15,
        help="How many recent uploads to scan per channel.",
    )
    parser.add_argument("--target", type=int, default=220, help="Number of comments to collect.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("labeled_dataset.csv"),
        help="Output CSV path.",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Append to an existing CSV instead of overwriting it.",
    )
    args = parser.parse_args()

    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        raise SystemExit("Set YOUTUBE_API_KEY before running collect_youtube.py")

    video_refs: list[tuple[str, str]] = []
    seen_video_ids: set[str] = set()

    def add_video(video_id: str, title: str = "") -> None:
        if video_id and video_id not in seen_video_ids:
            seen_video_ids.add(video_id)
            video_refs.append((video_id, title or video_id))

    for ref in args.video_id:
        video_id = parse_video_ref(ref)
        if video_id:
            add_video(video_id)

    if args.videos_file:
        for line in load_lines(args.videos_file):
            video_id = parse_video_ref(line)
            if video_id:
                add_video(video_id)

    channel_refs = list(args.channel_id)
    if args.channels_file:
        channel_refs.extend(load_lines(args.channels_file))

    for channel_ref in channel_refs:
        channel_id = parse_channel_ref(channel_ref)
        if not channel_id:
            continue
        try:
            channel_videos = get_channel_video_ids(
                api_key,
                channel_id,
                args.max_videos_per_channel,
            )
        except (requests.HTTPError, ValueError) as exc:
            print(f"Skipping channel {channel_ref}: {exc}")
            continue
        for video_id, title in channel_videos:
            add_video(video_id, title)

    if not video_refs:
        raise SystemExit(
            "No videos found. Pass --video-id, --videos-file, --channel-id, or --channels-file."
        )

    rows = collect_comments(api_key, video_refs, args.target)
    write_csv(args.output, rows, append=args.append)
    print(f"Scanned {len(video_refs)} videos and wrote {len(rows)} comments to {args.output}")


if __name__ == "__main__":
    main()
