"""Count the available bilingual reasoning and language replay after the pinned exclusion."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path

TOPICS = {"logic", "probability", "mathematics", "ukrainian", "english-evidence", "concise", "recall"}
PINS = {
    "replay": "e1f581b6414609e22545a4e96d912ccf56dbbcd826d7aee1de07bc2e4c775f24",
    "exclusions": "5541f19a68eee79326dd15f7f082ea9de95c1bdc2194998054954a0365f7d404",
    "tokenizer": "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42",
}


def pinned_path(path, name):
    with path.open("rb") as file:
        actual = hashlib.file_digest(file, "sha256").hexdigest()
    if actual != PINS[name]:
        raise ValueError(f"{name} SHA-256 mismatch: {actual}")
    return path


def select(records, exclusions):
    by_group = defaultdict(list)
    identifiers = set()
    for row in records:
        if row["id"] in identifiers:
            raise ValueError("duplicate replay ID")
        identifiers.add(row["id"])
        by_group[row["group_id"]].append(row)
    if not exclusions <= identifiers:
        raise ValueError("unrecognized exclusion ID")

    kept, cross_topic = [], 0
    for group in by_group.values():
        excluded = sum(row["id"] in exclusions for row in group)
        if excluded:
            if excluded != len(group):
                raise ValueError("exclusions split a replay group")
            continue
        allowed = sum(row["topic"] in TOPICS for row in group)
        if allowed == len(group):
            kept.extend(group)
        elif allowed:
            cross_topic += 1
    return kept, cross_topic


def measure(records, tokenizer):
    max_by_group = defaultdict(int)
    answer_tokens = []
    for offset in range(0, len(records), 512):
        batch = records[offset:offset + 512]
        together = [row["prompt"] + "\n" + row["response"] for row in batch]
        response = [row["response"] for row in batch]
        for row, tokens in zip(batch, tokenizer.encode_batch(together, add_special_tokens=False)):
            group = row["group_id"]
            max_by_group[group] = max(max_by_group[group], len(tokens.ids))
        answer_tokens.extend(len(tokens.ids) for tokens in tokenizer.encode_batch(response, add_special_tokens=False))

    groups, counts = defaultdict(set), defaultdict(Counter)
    for row, length in zip(records, answer_tokens):
        category = f"{row['topic']}/{row['language']}"
        group = row["group_id"]
        groups[category].add(group)
        counts[category].update({
            "rows": 1,
            "raw_response_tokens": length,
            "whole_group_rows_at_512": int(max_by_group[group] <= 512),
            "whole_group_rows_at_1024": int(max_by_group[group] <= 1024),
        })
    return {
        "groups": len(max_by_group),
        "rows": len(records),
        "by_topic_language": {name: values | {"groups": len(groups[name])} for name, values in counts.items()},
    }


def main():
    from tokenizers import Tokenizer

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, required=True)
    parser.add_argument("--exclude", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, required=True)
    args = parser.parse_args()

    with gzip.open(pinned_path(args.replay, "replay"), "rt", encoding="utf-8") as archive:
        records = [json.loads(line) for line in archive]
    with pinned_path(args.exclude, "exclusions").open(encoding="utf-8") as file:
        excluded = {json.loads(line)["id"] for line in file}
    tokenizer = Tokenizer.from_file(str(pinned_path(args.tokenizer, "tokenizer")))
    retained, cross_topic = select(records, excluded)
    report = {
        "schema": "lab_train.bilingual_supply_census.v1",
        "sources_sha256": PINS,
        "replay_rows": len(records),
        "excluded_rows": len(excluded),
        "partially_in_scope_groups_omitted": cross_topic,
        "topics": sorted(TOPICS),
        "selected": measure(retained, tokenizer),
    }
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
