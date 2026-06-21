"""Shared text normalization and filtering for comment collectors."""

from __future__ import annotations

import re

MIN_CHARS = 40
MAX_CHARS = 1200

DROP_PATTERNS = [
    re.compile(r"^\s*\?"),
    re.compile(
        r"^(what|how|why|when|where|which|who|can|could|should|would|is|are|do|does)\b",
        re.I,
    ),
    re.compile(r"\?$"),
    re.compile(
        r"^(congrats|congratulations|nice|great job|well done|love this|this is awesome|great video|amazing video)\b",
        re.I,
    ),
    re.compile(r"^(lol|lmao|haha|😂|🔥)\b", re.I),
    re.compile(r"^(thanks|thank you|ty)\b", re.I),
    re.compile(r"down \d+ lbs", re.I),
    re.compile(r"progress pic", re.I),
]

OFF_TOPIC_HINTS = [
    re.compile(r"\b(jeff|nippard)\b", re.I),
    re.compile(r"\b(accent|british looking|secretly irish|owns the gym|how much he makes)\b", re.I),
    re.compile(r"\b(love your content|amazing content|well researched|wonderful work)\b", re.I),
    re.compile(
        r"^(yep|yeah|makes sense|this is true|so true|exactly|true\.|agreed|same here)\b",
        re.I,
    ),
    re.compile(r"^(i've never seen|the way he|looks like|so funny|hilarious)\b", re.I),
    re.compile(r"don.t do cardio|🥵|😂", re.I),
]

CLAIM_HINTS = [
    re.compile(
        r"\b(because|due to|mechanism|protein|calorie|deficit|hypertrophy|catabolic|"
        r"progressive overload|rep(s)?|set(s)?|study|studies|research|meta-analysis)\b",
        re.I,
    ),
    re.compile(r"\b(you should|you need to|everyone knows|avoid|works best|forces growth)\b", re.I),
    re.compile(r"\b(when i|i found|i ran|i cut|my squat|my bench|personally|in my experience)\b", re.I),
    re.compile(r"\b\d+(\.\d+)?\s*(lbs|kg|g/lb|grams|cal|%|rep|set)\b", re.I),
    re.compile(r"\b\d+\s*[x×]\s*\d+\b", re.I),
]


def normalize_text(text: str) -> str:
    text = text.replace("\n", " ").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def should_drop(text: str) -> bool:
    if len(text) < MIN_CHARS or len(text) > MAX_CHARS:
        return True
    return any(pattern.search(text) for pattern in DROP_PATTERNS)


def review_flag(text: str) -> tuple[str, str]:
    """Return (flag, reason) where flag is likely_offtopic, likely_claim, or review."""
    cleaned = normalize_text(text)
    if not cleaned:
        return "likely_offtopic", "empty text"

    if len(cleaned) < MIN_CHARS:
        return "likely_offtopic", "too short for a substantive claim"
    if len(cleaned) > MAX_CHARS:
        return "review", "very long comment; check manually"

    if should_drop(cleaned):
        return "likely_offtopic", "matches collection drop pattern (question, praise, etc.)"

    for pattern in OFF_TOPIC_HINTS:
        if pattern.search(cleaned):
            return "likely_offtopic", f"meta or reaction pattern: {pattern.pattern[:40]}"

    claim_matches = sum(1 for pattern in CLAIM_HINTS if pattern.search(cleaned))
    if claim_matches >= 2:
        return "likely_claim", "multiple fitness-claim signals"
    if claim_matches == 1:
        return "likely_claim", "fitness-claim signal present"

    return "review", "no strong signal either way; read before keeping"
