"""Check the public evaluation supplement and emit only IDs and prompts for inference."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import unicodedata

HERE = Path(__file__).resolve().parent
FIELDS = {"id", "topic", "family", "language", "prompt", "response", "rubric"}
FILES = {
    "ukrainian": ("uk", {"uk": 50}),
    "spatial": ("sp", {"uk": 24, "en": 24}),
}


def canonical(prompt):
    normalized = unicodedata.normalize("NFKC", prompt).casefold()
    return "".join(c for c in normalized if c.isalnum())


def examples():
    seen = set()
    for topic, (prefix, counts) in FILES.items():
        languages = Counter()
        families = Counter()
        for i, raw in enumerate((HERE / (topic + ".jsonl")).read_text("utf-8").splitlines(), 1):
            item = json.loads(raw)
            if set(item) != FIELDS or not all(isinstance(x, str) and x.strip() for x in item.values()):
                raise ValueError(f"Malformed {topic} item {i}")
            if item["id"] != f"{prefix}-{i:03d}" or item["topic"] != topic:
                raise ValueError(f"Unexpected ID or topic in {topic} item {i}")
            if not re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", item["family"]):
                raise ValueError("Invalid family in " + item["id"])
            key = canonical(item["prompt"])
            if not key or key in seen:
                raise ValueError("Missing or duplicate prompt in " + item["id"])
            seen.add(key)
            languages[item["language"]] += 1
            families[item["family"]] += 1
            yield item
        if languages != counts or len(families) < 8:
            raise ValueError("Unexpected language or family coverage for " + topic)


def check_overlap(records, root):
    keys = {canonical(item["prompt"]): item["id"] for item in records}
    selection = json.loads((HERE.parent / "selection.json").read_text("utf-8"))
    for split in ("train", "check"):
        digest = sha256()
        with (root / (split + ".jsonl")).open("rb") as f:
            for line in f:
                digest.update(line)
                key = canonical(json.loads(line)["prompt"])
                if key in keys:
                    raise ValueError(f"{keys[key]} overlaps {split}")
        if digest.hexdigest() != selection[split]["sha256"]:
            raise ValueError("Unexpected input digest for " + split)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection", type=Path, help="directory created by ../build.py")
    args = parser.parse_args()
    records = list(examples())
    check_overlap(records, args.selection)
    for item in records:
        print(json.dumps({k: item[k] for k in ("id", "prompt")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
