"""Score exact probability fractions and impossible-event errors."""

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
        return [json.loads(line) for line in stream]


def index(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate ID")
    return result


def score(keys, predictions):
    keys, observed = index(keys), index(predictions)
    if observed.keys() - keys.keys():
        raise ValueError("unexpected prediction")
    metrics, worlds = defaultdict(Counter), defaultdict(list)
    for ident, key in keys.items():
        answer = observed.get(ident, {}).get("answer", "")
        first = next((line.strip() for line in answer.splitlines() if line.strip()), "")
        match = re.fullmatch(r"(\d{1,8})\s*/\s*([1-9]\d{0,7})", first)
        pair = tuple(map(int, match.groups())) if match else None
        value = Fraction(*pair) if pair is not None else None
        gold = Fraction(*key["probability"])
        numerical = value == gold
        reduced = pair == tuple(key["probability"])
        impossible = not gold
        for scope in (
            "all",
            key["language"],
            key["kind"],
            "withdrawal" if key["withdrawal"] else "correction",
            "zero" if impossible else "nonzero",
        ):
            metrics[scope].update(
                rows=1,
                probability_correct=numerical,
                reduced_correct=reduced,
                invalid=value is None or value > 1,
                false_positive_mass=impossible and value is not None and value > 0,
                missing=ident not in observed,
            )
        worlds[key["group_id"]].append(reduced)
    if any(len(values) != 24 for values in worlds.values()):
        raise ValueError("incomplete world key")
    return {
        "rows": metrics,
        "worlds": len(worlds),
        "complete_worlds": sum(all(values) for values in worlds.values()),
    }


def independent_baseline(keys):
    predictions = [
        {"id": k["id"], "answer": "/".join(map(str, k["independent_probability"]))}
        for k in keys
    ]
    return score(keys, predictions)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--predictions", type=Path)
    group.add_argument("--independent-baseline", action="store_true")
    args = p.parse_args()
    keys = read(args.key)
    result = (
        independent_baseline(keys)
        if args.independent_baseline
        else score(keys, read(args.predictions))
    )
    print(json.dumps(result, indent=2, sort_keys=True))
