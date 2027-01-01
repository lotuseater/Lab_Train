"""Check the public pack output at its consumer boundary."""
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import sys


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


root = Path(sys.argv[1])
audit = json.loads((root / "audit.json").read_text())
assert all(audit[split][key] == value for split, expected in {
    "train": {"rows": 38, "photos": 7, "masks": 16, "backgrounds": 3},
    "held": {"rows": 32, "photos": 5, "masks": 11, "backgrounds": 5},
}.items() for key, value in expected.items())
for split in ("train", "held"):
    rows = lines(root / split / "inputs.jsonl")
    keys = lines(root / split / "targets.jsonl")
    groups = defaultdict(list)
    for row, key in zip(rows, keys, strict=True):
        assert row["id"] == key["id"]
        assert set(row) == {"id", "image", "image_sha256", "size", "prompt", "anchor", "language"}
        assert all(type(coord) is int and 0 <= coord <= 1000 for coord in row["anchor"])
        assert f"/{split}/images/" in row["image"]
        answer = key["answer"]
        if answer["status"] == "outlined":
            assert key["mask_id"]
            assert sum(answer["runs"]) == 576
            assert answer["runs"][0] >= 0 and all(value > 0 for value in answer["runs"][1:])
        else:
            assert key["mask_id"] is None and answer == {"status": "target_absent"}
        groups[key["pair_group"]].append((row, key["answer"]))
    for group in groups.values():
        assert sum(answer["status"] == "outlined" for _, answer in group) >= 2
        for (left, left_answer), (right, right_answer) in combinations(group, 2):
            for field in ("image", "image_sha256", "size", "prompt", "language"):
                assert left[field] == right[field]
            assert left["anchor"] != right["anchor"] and left_answer != right_answer
    print(f"{split}: {len(rows)} rows and {len(groups)} exact-prompt intervention groups")
