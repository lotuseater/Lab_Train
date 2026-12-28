"""Score endpoint counts, event traces, and all matched transfer edits."""

import argparse
from collections import Counter, defaultdict
import gzip
from itertools import product
import json
from pathlib import Path
import re


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def parse(text):
    lines = [s.strip() for s in text.splitlines() if s.strip()] if isinstance(text, str) else []
    count = int(lines[0]) if lines and re.fullmatch(r"\d{1,9}", lines[0]) else None
    trace = None
    if len(lines) > 1:
        codes = re.split(r"[\s,]+", lines[1].replace("−", "-"))
        if all(re.fullmatch(r"[+-]?\d{1,9}", value) for value in codes):
            trace = tuple(map(int, codes))
    return count, trace


def score(key_rows, predictions):
    keys = {row["id"]: row for row in key_rows}
    if len(keys) != len(key_rows):
        raise ValueError("duplicate key ID")
    observed = {}
    for row in predictions:
        identifier = row["id"]
        if identifier not in keys or identifier in observed:
            raise ValueError(f"unexpected or duplicate prediction: {identifier}")
        observed[identifier] = parse(row["answer"])
    metrics, grids, pairs, worlds = (defaultdict(dict) for _ in range(4))
    for identifier, key in keys.items():
        count, trace = observed.get(identifier, (None, None))
        count_right, trace_right = count == key["count"], trace == tuple(key["trace"])
        name = f"{key['language']}/{key['variant']}"
        for cell_name in ("overall", name):
            metrics.setdefault(cell_name, Counter()).update({
                "rows": 1, "count_right": int(count_right), "trace_right": int(trace_right),
                "count_and_trace_right": int(count_right and trace_right),
                "missing": int(identifier not in observed),
                "invalid_count": int(identifier in observed and count is None),
                "invalid_trace": int(identifier in observed and (trace is None or len(trace) != len(key["trace"]))),
            })
        cell = tuple(key["cell"])
        grid = grids[key["group_id"], name]
        if cell in grid:
            raise ValueError("duplicate paired cell")
        grid[cell] = count_right, trace_right

    axes = ("direction_change", "item_change", "unrelated_transfer")
    for (group, name), grid in grids.items():
        if set(grid) != set(product((0, 1), repeat=3)):
            raise ValueError("incomplete intervention grid")
        worlds[group][name] = all(all(correct) for correct in grid.values())
        for cell, correct in grid.items():
            for axis, label in enumerate(axes):
                if cell[axis]:
                    continue
                other = grid[(*cell[:axis], 1, *cell[axis + 1:])]
                pairs.setdefault(f"{name}/{label}", Counter()).update({
                    "pairs": 1,
                    "both_counts_right": int(correct[0] and other[0]),
                    "both_traces_right": int(correct[1] and other[1]),
                    "both_joint_right": int(all(correct) and all(other)),
                })
    if any(set(world) != {"en/base", "en/layout", "uk/base", "uk/layout"} for world in worlds.values()):
        raise ValueError("incomplete bilingual or layout world")
    return {"rows": metrics, "pairs": pairs, "worlds": len(worlds),
            "complete_worlds": sum(all(world.values()) for world in worlds.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(list(read(args.key)), read(args.predictions)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
