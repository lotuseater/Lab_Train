"""Score the reduced fraction and reported percentage as separate endpoints."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re

FRACTION = re.compile(r"([0-9]+)/([1-9][0-9]*)")
PERCENT = re.compile(r"(100|[1-9]?[0-9])\s*%")


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def parse(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()] if isinstance(text, str) else []
    exact = FRACTION.fullmatch(lines[0]) if lines else None
    percent = PERCENT.fullmatch(lines[1]) if len(lines) > 1 else None
    return exact[0] if exact else None, int(percent[1]) if percent else None


def score(key_rows, predictions):
    keys = {row["id"]: row for row in key_rows}
    if len(keys) != len(key_rows):
        raise ValueError("duplicate key ID")
    outputs = {}
    for row in predictions:
        identifier = row["id"]
        if identifier not in keys or identifier in outputs:
            raise ValueError(f"unexpected or duplicate prediction: {identifier}")
        outputs[identifier] = parse(row["answer"])
    metrics = defaultdict(Counter)
    pairs = defaultdict(dict)
    for identifier, key in keys.items():
        exact, percent = outputs.get(identifier, (None, None))
        bits = exact == key["fraction"], percent == key["percent"]
        cell = f"{key['language']}/{key['variant']}/factor{key['axis']}"
        for name in ("overall", cell):
            metrics[name].update({
                "rows": 1, "exact_fraction_right": int(bits[0]), "whole_percent_right": int(bits[1]),
                "both_right": int(all(bits)), "missing": int(identifier not in outputs),
                "unrecognized_fraction": int(identifier in outputs and exact is None),
                "unrecognized_percent": int(identifier in outputs and percent is None),
            })
        pair = pairs[key["group_id"], cell]
        if key["arm"] in pair:
            raise ValueError("duplicate pair arm in key")
        pair[key["arm"]] = bits
    grouped = defaultdict(Counter)
    worlds = defaultdict(list)
    for (group, cell), pair in pairs.items():
        if set(pair) != {0, 1}:
            raise ValueError("incomplete pair in key")
        exact = all(bits[0] for bits in pair.values())
        percent = all(bits[1] for bits in pair.values())
        grouped[cell].update({"pairs": 1, "fraction_pair_right": int(exact), "percent_pair_right": int(percent),
                              "joint_pair_right": int(exact and percent)})
        worlds[group].append(exact and percent)
    if any(len(cells) != 4 for cells in worlds.values()):
        raise ValueError("each world must have all language and format variants")
    return {"rows": metrics, "matched_pairs": grouped, "worlds": len(worlds),
            "all_languages_formats_and_arms_right": sum(all(cells) for cells in worlds.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(list(read(args.key)), read(args.predictions)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
