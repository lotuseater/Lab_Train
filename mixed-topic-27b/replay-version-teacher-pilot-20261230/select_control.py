"""Build the fixed pilot baseline from reviewed ordinary replay train rows."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import unicodedata


SOURCE_SHA = "e1f581b6414609e22545a4e96d912ccf56dbbcd826d7aee1de07bc2e4c775f24"
EXCLUSIONS_SHA = "5541f19a68eee79326dd15f7f082ea9de95c1bdc2194998054954a0365f7d404"
TOPICS = {"analysis", "concise", "english-evidence", "planning", "recall", "ukrainian"}
ROWS_PER_LANGUAGE = 2048


def pinned(path, expected):
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError(f"digest mismatch: {path}")
    return payload


def normal_prompt(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def select(source, exclusions, eligible):
    excluded = {json.loads(line)["id"] for line in pinned(exclusions, EXCLUSIONS_SHA).splitlines()}
    rows = map(json.loads, gzip.decompress(pinned(source, SOURCE_SHA)).splitlines())
    candidates = [
        row for row in rows
        if row["id"] in eligible and row["id"] not in excluded and row["topic"] in TOPICS
    ]
    candidates.sort(key=lambda row: hashlib.sha256(f'11419/{row["id"]}'.encode()).digest())
    selected = {"en": [], "uk": []}
    ids, groups, prompts = set(), set(), set()
    for row in candidates:
        bucket = selected[row["language"]]
        prompt = normal_prompt(row["prompt"])
        if (len(bucket) == ROWS_PER_LANGUAGE or row["id"] in ids
                or row["group_id"] in groups or prompt in prompts):
            continue
        bucket.append(row)
        ids.add(row["id"])
        groups.add(row["group_id"])
        prompts.add(prompt)
    if any(len(bucket) != ROWS_PER_LANGUAGE for bucket in selected.values()):
        raise ValueError(f"insufficient complete independent rows: { {k: len(v) for k, v in selected.items()} }")
    # Prepare replaces offset 8 in each 16-row block. The teacher is English.
    # Preserve the baseline's bilingual row ratio by replacing English rows.
    ordered = []
    for start in range(0, ROWS_PER_LANGUAGE, 8):
        ordered.extend(selected["en"][start:start + 7])
        ordered.append(selected["uk"][start])
        ordered.append(selected["en"][start + 7])
        ordered.extend(selected["uk"][start + 1:start + 8])
    return ordered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("exclusions", type=Path)
    parser.add_argument("eligible", type=Path, help="one complete native TextReader row ID per line")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    lines = select(args.source, args.exclusions, set(args.eligible.read_text().splitlines()))
    args.output.write_text(
        "".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in lines),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
