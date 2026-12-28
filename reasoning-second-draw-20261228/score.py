"""Score exact fractions and both-correct replacement pairs by world."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import json
from pathlib import Path
import re


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        rows = list(map(json.loads, stream))
    index = {row["id"]: row for row in rows}
    if len(index) != len(rows):
        raise ValueError("duplicate IDs")
    return index


def score(keys, predictions):
    if keys.keys() != predictions.keys():
        raise ValueError("predictions must match all and only held IDs")
    groups, totals, pairs = (
        defaultdict(dict),
        defaultdict(Counter),
        defaultdict(Counter),
    )
    for ident, key in keys.items():
        text = predictions[ident]["answer"].strip()
        answer = Fraction(text) if re.fullmatch(r"[0-9]+/[1-9][0-9]*", text) else None
        exact = answer == Fraction(key["answer"])
        for bucket in ("all", key["language"], key["procedure"]):
            totals[bucket].update(
                rows=1, correct=exact, reduced=exact and text == key["answer"]
            )
        group = key["world_id"], key["language"], key["direction"]
        proc = key["procedure"]
        if proc in groups[group]:
            raise ValueError("duplicate arm")
        groups[group][proc] = answer, exact
    worlds = defaultdict(list)
    for (world, language, _), cells in groups.items():
        if cells.keys() != {"with", "without"}:
            raise ValueError("incomplete pair")
        a, b = cells["with"], cells["without"]
        worlds[world].extend((a[1], b[1]))
        for bucket in ("all", language):
            pairs[bucket].update(
                pairs=1,
                both_correct=a[1] and b[1],
                changed=a[0] is not None and b[0] is not None and a[0] != b[0],
            )
    if any(len(group) != 8 for group in worlds.values()):
        raise ValueError("incomplete world")
    return {
        "rows": totals,
        "pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(values) for values in worlds.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", type=Path, required=True)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument("--predictions", type=Path)
    modes.add_argument("--shortcut", choices=("always_replace", "same_ticket"))
    args = cli.parse_args()
    keys = read(args.key)
    predictions = (
        {i: {"answer": k[args.shortcut]} for i, k in keys.items()}
        if args.shortcut
        else read(args.predictions)
    )
    print(json.dumps(score(keys, predictions), indent=2, sort_keys=True))
