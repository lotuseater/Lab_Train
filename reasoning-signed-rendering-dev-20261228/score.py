"""Score class choice and paired invariance separately from literal formatting."""

import argparse
from collections import Counter, defaultdict
import gzip
from itertools import product
import json
from pathlib import Path
import unicodedata


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf8") as f:
        return [json.loads(line) for line in f]


def index(rows):
    items = {r["id"]: r for r in rows}
    if len(items) != len(rows):
        raise ValueError("duplicate ID")
    return items


def score(keys, predictions):
    keys, predictions = index(keys), index(predictions)
    if predictions.keys() - keys.keys():
        raise ValueError("unexpected ID")
    stats, groups = defaultdict(Counter), defaultdict(dict)
    for ident, key in keys.items():
        text = predictions.get(ident, {}).get("answer", "")
        raw = next((line.strip() for line in text.splitlines() if line.strip()), "")
        label = unicodedata.normalize("NFC", raw).casefold().strip(' «»\".!')
        hit = label == key["label"]
        language = key["language"]
        for bucket in ("all", language, key["verdict"], f"depth/{key['matched_depth']}/{key['verdict']}"):
            stats[bucket].update({"rows": 1, "class_correct": hit, "literal_answer": text.strip() == key["label"],
                                  "missing": ident not in predictions})
        groups[key["group_id"]][language, *key["cell"]] = (label, hit)
    summary, contrasts = Counter(), defaultdict(Counter)
    for world in groups.values():
        if set(world) != set(product(("en", "uk"), (0, 1), (0, 1), range(3))):
            raise ValueError("incomplete world")
        summary.update({"worlds": 1, "complete_all_cells": all(hit for _, hit in world.values())})
        for (language, name, order, verdict), (label, hit) in world.items():
            if not name:
                other, passed = world[language, 1, order, verdict]
                contrasts["renaming"].update({"pairs": 1, "both_right": hit and passed,
                                               "changed_output": label != other})
            if not order:
                other, passed = world[language, name, 1, verdict]
                contrasts["rule_order"].update({"pairs": 1, "both_right": hit and passed,
                                                 "changed_output": label != other})
            if verdict == 0:
                contrasts["truth_triplet"].update({"triplets": 1, "complete": all(
                    world[language, name, order, v][1] for v in range(3))})
    return {"rows": stats, "contrasts": contrasts, "worlds": summary}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(score(read(args.key), read(args.predictions)), indent=2, sort_keys=True))
