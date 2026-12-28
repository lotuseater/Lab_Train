"""Score complete wording and direction contrasts with world identity held out."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path

from build import FORMS


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate IDs")
    return result


def score(keys, predictions):
    if keys.keys() != predictions.keys():
        raise ValueError("predictions must contain all and only held IDs")
    rows, grouped, pairs = defaultdict(Counter), defaultdict(dict), defaultdict(Counter)
    for ident, key in keys.items():
        answer = predictions[ident]["answer"].strip().casefold()
        correct = answer == key["answer"]
        for name in ("all", key["form"], key["language"], key["verdict"]):
            rows[name].update(rows=1, correct=correct)
        group = tuple(
            key[name]
            for name in ("world_id", "language", "observation", "query_polarity")
        )
        cell = (key["direction"], key["form"])
        if cell in grouped[group]:
            raise ValueError("duplicate contrast cell")
        grouped[group][cell] = (answer, correct)
    worlds = defaultdict(list)
    for group, grid in grouped.items():
        if grid.keys() != {(d, f) for d in (0, 1) for f in FORMS}:
            raise ValueError("incomplete direction and form grid")
        worlds[group[0]].extend(correct for _, correct in grid.values())
        for f in FORMS:
            a, b = grid[0, f], grid[1, f]
            pairs[f"flip/{f}"].update(
                pairs=1, both_correct=a[1] and b[1], changed=a[0] != b[0]
            )
        for d in (0, 1):
            for f in FORMS[1:]:
                a, b = grid[d, "if"], grid[d, f]
                pairs[f"invariant/{f}"].update(
                    pairs=1, both_correct=a[1] and b[1], changed=a[0] != b[0]
                )
    if any(len(values) != 48 for values in worlds.values()):
        raise ValueError("incomplete bilingual world")
    return {
        "rows": rows,
        "pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(values) for values in worlds.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", type=Path, required=True)
    options = cli.add_mutually_exclusive_group(required=True)
    options.add_argument("--predictions", type=Path)
    options.add_argument("--position-only", action="store_true")
    args = cli.parse_args()
    keys = read(args.key)
    predictions = (
        {ident: {"answer": key["position_only"]} for ident, key in keys.items()}
        if args.position_only
        else read(args.predictions)
    )
    print(json.dumps(score(keys, predictions), indent=2, sort_keys=True))
