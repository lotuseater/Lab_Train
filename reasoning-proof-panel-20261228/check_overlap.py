"""Check normalized exact prompt matches against explicitly supplied JSONL banks."""

import argparse
import hashlib
import json
from pathlib import Path
import unicodedata

from score import read_rows


def normalize(prompt):
    return " ".join(unicodedata.normalize("NFKC", prompt).casefold().split())


def check(panel, sources):
    prompts = {
        split: {normalize(row["prompt"]) for row in read_rows(panel / filename)}
        for split, filename in (("train", "train.jsonl.gz"), ("held", "held-input.jsonl.gz"))
    }
    results = {}
    for label, path, field in sources:
        rows = read_rows(path)
        values = [normalize(row[field]) for row in rows]
        results[label] = {
            "rows": len(values),
            "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "train_matches": sum(prompt in prompts["train"] for prompt in values),
            "held_matches": sum(prompt in prompts["held"] for prompt in values),
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, default=Path("data"))
    parser.add_argument("--source", nargs=3, required=True, action="append", metavar=("LABEL", "FILE", "PROMPT_FIELD"))
    args = parser.parse_args()
    sources = [(label, Path(filename), field) for label, filename, field in args.source]
    results = check(args.panel, sources)
    print(json.dumps(results, indent=2, sort_keys=True))
    if any(row["train_matches"] or row["held_matches"] for row in results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
