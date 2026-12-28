"""Report correct preservation and correct change separately."""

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
        indexed = {}
        for row in map(json.loads, stream):
            if row["id"] in indexed:
                raise ValueError("duplicate ID")
            indexed[row["id"]] = row
    return indexed


def delta_sign(value):
    if value < 0:
        return "negative"
    if value > 0:
        return "positive"
    return "zero"


def score(keys, predictions):
    if predictions.keys() != keys.keys():
        raise ValueError("predictions must match the held IDs exactly")
    groups, metrics, worlds = defaultdict(dict), defaultdict(Counter), defaultdict(list)
    for k in keys.values():
        lines = predictions[k["id"]]["answer"].strip().splitlines()
        line = lines[0].strip().removesuffix(".") if lines else ""
        answer = Fraction(line) if re.fullmatch(r"[0-9]+/[1-9][0-9]*", line) else None
        if answer is not None and answer > 1:
            answer = None
        expected = Fraction(k["answer"])
        pair = k["world_id"], k["language"], k["direction"], k["condition"]
        if k["keep"] in groups[pair]:
            raise ValueError("duplicate replacement arm")
        groups[pair][k["keep"]] = answer, answer == expected, expected
    for (world, lang, _, condition), pair in groups.items():
        if pair.keys() != {0, 1}:
            raise ValueError("incomplete pair")
        a, b = pair[0], pair[1]
        valid = a[0] is not None and b[0] is not None
        expected_delta = b[2] - a[2]
        sign = delta_sign(expected_delta)
        if (sign == "zero") != (condition == "invariant"):
            raise ValueError("key condition disagrees with its exact delta")
        observed_delta = b[0] - a[0] if valid else None
        for name in (condition, f"{condition}/{lang}", "all", f"delta/{sign}"):
            metrics[name].update(
                pairs=1,
                both_correct=a[1] and b[1],
                both_parse=valid,
                output_changed=valid and a[0] != b[0],
                rows_correct=a[1] + b[1],
                delta_exact=valid and observed_delta == expected_delta,
                delta_sign_correct=valid and delta_sign(observed_delta) == sign,
            )
        worlds[world].extend((a[1], b[1]))
    if any(len(values) != 16 for values in worlds.values()):
        raise ValueError("incomplete bilingual world")
    return {
        "metrics": metrics,
        "worlds": len(worlds),
        "complete_worlds": sum(all(values) for values in worlds.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", type=Path, required=True)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--predictions", type=Path)
    mode.add_argument("--control", choices=("always_replace", "forced_flip"))
    args = cli.parse_args()
    keys = read(args.key)
    predictions = (
        {i: {"answer": k[args.control]} for i, k in keys.items()}
        if args.control
        else read(args.predictions)
    )
    print(json.dumps(score(keys, predictions), indent=2, sort_keys=True))
