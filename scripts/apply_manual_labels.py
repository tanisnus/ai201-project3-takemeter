#!/usr/bin/env python3
"""Apply human-reviewed labels to the flagged prelabel CSV."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "labeled_dataset_with_prelabels_flagged.csv"
OUTPUT_ALL = ROOT / "labeled_dataset_with_prelabels_flagged.csv"
OUTPUT_FINAL = ROOT / "labeled_dataset.csv"

# 1-based row index -> (label or None, note suffix)
# None label means DROP (out of scope)
DECISIONS: dict[int, tuple[str | None, str]] = {
    1: ("unsupported_claim", ""),
    2: (None, "DROP: meta agreement, no claim"),
    3: ("unsupported_claim", ""),
    4: ("evidence_based", "ranked interventions with percentages"),
    5: ("anecdote", ""),
    6: (None, "DROP: thin personal aside, not a classifiable claim"),
    7: (None, "DROP: meta agreement"),
    8: ("unsupported_claim", ""),
    9: ("anecdote", ""),
    10: ("anecdote", ""),
    11: (None, "DROP: meta reaction"),
    12: ("unsupported_claim", ""),
    13: (None, "DROP: off-topic"),
    14: (None, "DROP: off-topic"),
    15: (None, "DROP: off-topic"),
    16: ("anecdote", ""),
    17: ("anecdote", ""),
    18: ("unsupported_claim", ""),
    19: ("unsupported_claim", ""),
    20: ("anecdote", ""),
    21: (None, "DROP: creator appreciation"),
    22: (None, "DROP: off-topic reply"),
    23: ("unsupported_claim", ""),
    24: (None, "DROP: no fitness claim"),
    25: ("unsupported_claim", ""),
    26: (None, "DROP: video summary, not a claim"),
    27: ("unsupported_claim", ""),
    28: ("anecdote", "trainer/client experience"),
    29: (None, "DROP: thin personal aside"),
    30: ("unsupported_claim", ""),
    31: (None, "DROP: meta reaction"),
    32: (None, "DROP: meta/history"),
    33: (None, "DROP: meta reaction"),
    34: (None, "DROP: meta reaction"),
    35: (None, "DROP: meta reaction"),
    36: (None, "DROP: meta joke"),
    37: (None, "DROP: reaction"),
    38: (None, "DROP: off-topic"),
    39: ("unsupported_claim", "video recap; ~80 cal stated without source"),
    40: ("anecdote", ""),
    41: ("unsupported_claim", "spot-reduction style claim"),
    42: (None, "DROP: advertisement"),
    43: ("anecdote", "personal journey; general rec at end"),
    44: ("anecdote", ""),
    45: ("anecdote", ""),
    46: ("anecdote", ""),
    47: ("anecdote", ""),
    48: ("anecdote", ""),
    49: ("anecdote", ""),
    50: (None, "DROP: thin reply"),
    51: (None, "DROP: no claim"),
    52: ("anecdote", "personal calorie tracking"),
    53: ("unsupported_claim", ""),
    54: ("anecdote", "meta reply about prior comment"),
    55: (None, "DROP: thin reply"),
    56: ("unsupported_claim", ""),
    57: ("anecdote", ""),
    58: (None, "DROP: thank-you"),
    59: (None, "DROP: off-topic"),
    60: ("anecdote", ""),
    61: (None, "DROP: spam/meta"),
    62: (None, "DROP: thin agreement"),
    63: ("anecdote", ""),
    64: ("unsupported_claim", ""),
    65: ("unsupported_claim", ""),
    66: ("unsupported_claim", "personal opener + general fat-loss rule"),
    67: (None, "DROP: agreement"),
    68: ("anecdote", ""),
    69: ("anecdote", ""),
    70: ("anecdote", ""),
    71: ("unsupported_claim", ""),
    72: (None, "DROP: preference reply"),
    73: (None, "DROP: thin reply"),
    74: (None, "DROP: advertisement"),
    75: (None, "DROP: thank-you/meta"),
    76: ("anecdote", ""),
    77: (None, "DROP: reaction"),
    78: ("unsupported_claim", ""),
    79: (None, "DROP: meta joke"),
    80: (None, "DROP: advertisement"),
    81: ("anecdote", ""),
    82: ("anecdote", ""),
    83: ("anecdote", ""),
    84: ("anecdote", ""),
    85: (None, "DROP: link only"),
    86: (None, "DROP: thin personal aside"),
    87: ("anecdote", ""),
    88: ("anecdote", ""),
    89: ("anecdote", ""),
    90: (None, "DROP: creator appreciation"),
    91: ("anecdote", ""),
    92: ("anecdote", ""),
    93: ("unsupported_claim", ""),
    94: ("anecdote", ""),
    95: ("anecdote", ""),
    96: ("unsupported_claim", "generalizes personal knee experience"),
    97: ("anecdote", ""),
    98: ("anecdote", ""),
    99: ("anecdote", ""),
    100: (None, "DROP: thin reply"),
    101: ("anecdote", ""),
    102: ("unsupported_claim", ""),
    103: (None, "DROP: timestamp"),
    104: ("unsupported_claim", "personal history + general warmup rule"),
    105: (None, "DROP: meta appreciation"),
    106: ("unsupported_claim", ""),
    107: (None, "DROP: meta appreciation"),
    108: (None, "DROP: reaction"),
    109: (None, "DROP: off-topic"),
    110: (None, "DROP: off-topic"),
    111: (None, "DROP: meta"),
    112: ("anecdote", ""),
    113: ("anecdote", "long personal n=1 story"),
    114: (None, "DROP: creator appreciation"),
    115: ("anecdote", ""),
    116: ("anecdote", ""),
    117: ("anecdote", ""),
    118: ("anecdote", ""),
    119: ("unsupported_claim", "general advice from personal n=1"),
    120: ("anecdote", ""),
    121: ("anecdote", ""),
    122: ("evidence_based", "calorie math estimate"),
    123: ("unsupported_claim", ""),
    124: ("anecdote", "mostly personal training history"),
    125: ("unsupported_claim", ""),
    126: ("unsupported_claim", ""),
    127: ("anecdote", ""),
    128: ("unsupported_claim", ""),
    129: ("unsupported_claim", ""),
    130: (None, "DROP: thank-you/personal update"),
    131: ("anecdote", ""),
    132: (None, "DROP: creator appreciation"),
    133: (None, "DROP: thin personal goal"),
    134: (None, "DROP: spam"),
    135: ("anecdote", "personal routine; 70% rule stated casually"),
    136: (None, "DROP: reaction/thank-you"),
    137: (None, "DROP: thank-you"),
    138: ("unsupported_claim", "cherry-picking accusation without evidence"),
    139: ("unsupported_claim", ""),
    140: ("anecdote", "personal diabetic n=1"),
    141: ("unsupported_claim", ""),
    142: ("evidence_based", "deficit via diet vs diet+cardio micronutrient logic"),
    143: ("evidence_based", "less food = fewer micronutrients"),
    144: ("unsupported_claim", ""),
    145: ("unsupported_claim", ""),
    146: ("unsupported_claim", ""),
    147: ("anecdote", ""),
    148: ("anecdote", ""),
    149: ("evidence_based", "HR zone percentages"),
    150: ("unsupported_claim", ""),
    151: (None, "DROP: thin reply"),
    152: ("anecdote", ""),
    153: (None, "DROP: creator appreciation"),
    154: (None, "DROP: question to creator"),
    155: ("unsupported_claim", "bro-protocol without evidence"),
    156: ("anecdote", ""),
    157: (None, "DROP: joke"),
    158: ("anecdote", "mostly personal coaching experience"),
    159: ("anecdote", ""),
    160: (None, "DROP: meta agreement"),
    161: ("unsupported_claim", ""),
    162: ("anecdote", ""),
    163: (None, "DROP: meta meme"),
    164: ("anecdote", ""),
    165: ("anecdote", ""),
    166: ("evidence_based", "caloric deficit principle"),
    167: ("unsupported_claim", ""),
    168: ("anecdote", ""),
    169: (None, "DROP: agreement"),
    170: ("anecdote", ""),
    171: ("unsupported_claim", ""),
    172: (None, "DROP: personal trauma context, not fitness claim"),
    173: (None, "DROP: supportive reply"),
    174: ("unsupported_claim", ""),
    175: (None, "DROP: thin personal aside"),
    176: ("unsupported_claim", ""),
    177: ("unsupported_claim", "pseudo-mechanism"),
    178: (None, "DROP: creator appreciation"),
    179: (None, "DROP: meta"),
    180: ("anecdote", ""),
    181: ("anecdote", ""),
    182: (None, "DROP: thank-you/meta"),
    183: ("unsupported_claim", ""),
    184: ("anecdote", ""),
    185: (None, "DROP: thank-you/meta"),
    186: ("unsupported_claim", "personal story + general layoff advice"),
    187: (None, "DROP: meta"),
    188: ("anecdote", ""),
    189: (None, "DROP: thin reaction"),
    190: ("anecdote", ""),
    191: (None, "DROP: thank-you"),
    192: (None, "DROP: creator appreciation"),
    193: (None, "DROP: thank-you"),
    194: ("unsupported_claim", "personal result + general female rule"),
    195: (None, "DROP: creator appreciation"),
    196: ("anecdote", ""),
    197: (None, "DROP: thank-you"),
    198: ("anecdote", ""),
    199: (None, "DROP: question"),
    200: (None, "DROP: supportive reply"),
    201: (None, "DROP: supportive reply"),
    202: ("anecdote", ""),
    203: ("anecdote", ""),
    204: ("anecdote", ""),
    205: ("anecdote", ""),
    206: ("anecdote", ""),
    207: ("anecdote", ""),
    208: (None, "DROP: meta appreciation"),
    209: ("anecdote", ""),
    210: (None, "DROP: thank-you/meta"),
    211: (None, "DROP: creator appreciation"),
    212: (None, "DROP: production praise"),
    213: (None, "DROP: creator appreciation"),
    214: ("anecdote", ""),
    215: ("unsupported_claim", "preference + general fat-loss claim"),
    216: (None, "DROP: question"),
    217: (None, "DROP: meta"),
    218: (None, "DROP: creator appreciation"),
    219: ("unsupported_claim", ""),
    220: ("unsupported_claim", "personal experience generalized to everyone"),
    221: (None, "DROP: thank-you"),
    222: (None, "DROP: thank-you"),
    223: (None, "DROP: creator appreciation"),
    224: ("unsupported_claim", ""),
    225: (None, "DROP: question to creator"),
    226: ("anecdote", ""),
    227: (None, "DROP: supportive reply"),
    228: (None, "DROP: supportive reply"),
    229: (None, "DROP: creator appreciation"),
    230: ("unsupported_claim", ""),
    231: ("anecdote", ""),
    232: ("anecdote", "personal preference"),
    233: ("anecdote", ""),
    234: (None, "DROP: off-topic"),
    235: ("anecdote", ""),
    236: (None, "DROP: thank-you"),
    237: (None, "DROP: creator appreciation"),
    238: ("anecdote", ""),
    239: (None, "DROP: thin reaction"),
    240: ("anecdote", ""),
    241: ("anecdote", ""),
    242: ("unsupported_claim", ""),
    243: ("anecdote", "personal HR data"),
    244: (None, "DROP: creator appreciation"),
    245: ("anecdote", ""),
    246: ("anecdote", "personal experiment"),
    247: ("anecdote", "personal memory of reading"),
    248: (None, "DROP: question/request"),
    249: ("unsupported_claim", ""),
    250: ("unsupported_claim", ""),
}


def main() -> None:
    with INPUT.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
        fieldnames = list(rows[0].keys()) if rows else []

    if "final_label" not in fieldnames:
        fieldnames.append("final_label")

    kept: list[dict] = []
    counts: dict[str, int] = {}

    for index, row in enumerate(rows, start=1):
        decision = DECISIONS.get(index)
        if decision is None:
            raise SystemExit(f"Missing decision for row {index}")

        label, extra_note = decision
        existing_notes = row.get("notes", "").strip()
        if label:
            row["label"] = label
            row["final_label"] = label
            if extra_note:
                row["notes"] = f"{existing_notes}; {extra_note}".strip("; ").strip()
            kept.append(row)
            counts[label] = counts.get(label, 0) + 1
        else:
            row["label"] = ""
            row["final_label"] = ""
            drop_note = extra_note or "DROP"
            row["notes"] = f"{existing_notes}; {drop_note}".strip("; ").strip()

    with OUTPUT_ALL.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    final_fields = ["text", "label", "notes", "source", "thread_title"]
    with OUTPUT_FINAL.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=final_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(kept)

    total = len(kept)
    print(f"Labeled rows kept: {total}")
    for label in sorted(counts):
        pct = 100 * counts[label] / total
        print(f"  {label}: {counts[label]} ({pct:.1f}%)")
    print(f"Dropped: {len(rows) - total}")
    print(f"Wrote {OUTPUT_ALL.name} and {OUTPUT_FINAL.name}")


if __name__ == "__main__":
    main()
