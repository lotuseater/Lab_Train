"""Score complementary-state and conditional-direction interventions."""

import argparse
from collections import Counter, defaultdict
import gzip
from itertools import product
import json
from pathlib import Path


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    result = {r["id"]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate row id")
    return result


def score(keys, predictions):
    keys, outputs = index(keys), index(predictions)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected row id")
    census, pairs = defaultdict(Counter), defaultdict(Counter)
    grids = defaultdict(dict)
    for ident, key in keys.items():
        answer = outputs.get(ident, {}).get("answer", "")
        label = next((line.strip() for line in answer.splitlines() if line.strip()), "")
        label = label.casefold().strip(' «»"!.')
        correct = label == key["label"]
        for name in (
            "all",
            key["language"],
            key["verdict"],
            "none" if key["none"] else "exists",
        ):
            census[name].update(rows=1, correct=correct, missing=ident not in outputs)
        axis = key["reverse"], key["complement"], key["none"]
        grid = grids[key["group_id"], key["language"]]
        if axis in grid:
            raise ValueError("duplicate contrast cell")
        grid[axis] = correct, label, key["label"]
    cells = set(product((0, 1), repeat=3))
    worlds = defaultdict(list)
    for (group, _), grid in grids.items():
        if grid.keys() != cells:
            raise ValueError("incomplete contrast grid")
        worlds[group].extend(result[0] for result in grid.values())
        for mask, name in (
            ((1, 0, 0), "direction"),
            ((0, 1, 0), "state"),
            ((0, 0, 1), "quantifier"),
            ((1, 1, 0), "direction_and_state"),
        ):
            for cell, a in grid.items():
                partner = tuple(x ^ y for x, y in zip(cell, mask, strict=True))
                if cell < partner:
                    b = grid[partner]
                    category = "flip" if a[2] != b[2] else "invariant"
                    pairs[f"{name}/{category}"].update(
                        pairs=1,
                        both_correct=a[0] and b[0],
                        output_changed=a[1] != b[1],
                    )
    if any(len(results) != 16 for results in worlds.values()):
        raise ValueError("incomplete bilingual world")
    return {
        "rows": census,
        "pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(results) for results in worlds.values()),
    }


def converse_shortcut(keys):
    """Treat every implication as a biconditional, incorrectly inferring the other reading."""
    from build import LABELS

    return [
        {
            "id": k["id"],
            "answer": LABELS[k["language"]][
                "true" if k["complement"] == k["none"] else "false"
            ],
        }
        for k in keys
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--predictions", type=Path)
    mode.add_argument("--converse-shortcut", action="store_true")
    args = parser.parse_args()
    keys = read(args.key)
    outputs = (
        converse_shortcut(keys) if args.converse_shortcut else read(args.predictions)
    )
    print(json.dumps(score(keys, outputs), sort_keys=True, indent=2))
