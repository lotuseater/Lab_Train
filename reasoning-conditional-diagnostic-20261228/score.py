"""Separate the eligible scope, probability roles and weighted support in development outputs."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from fractions import Fraction
from pathlib import Path
import re


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    result = {r["id"]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate ID")
    return result


def reduced(line):
    if re.fullmatch(r"\d{1,7}/[1-9]\d{0,6}", line):
        number = Fraction(line)
        if str(number) == line:
            return line
    return None


def score(keys, predictions):
    keys, predictions = index(keys), index(predictions)
    if predictions.keys() - keys.keys():
        raise ValueError("unexpected prediction ID")
    stats, worlds = defaultdict(Counter), defaultdict(dict)
    for ident, key in keys.items():
        text = predictions.get(ident, {}).get("answer", "")
        rows = [line.strip() for line in text.splitlines() if line.strip()]
        lines = rows + [""] * 5
        probabilities = tuple(reduced(line) == expected
                              for line, expected in zip(lines[:3], key["fractions"], strict=True))
        observed = lines[3].split()
        count_ok = tuple(x == str(y) for x, y in zip(observed, key["counts"], strict=True)) if len(observed) == 5 else (False,) * 5
        codes = re.split(r"[\s,]+", lines[4]) if lines[4] else []
        scope = sorted(codes) == sorted(key["selected_codes"])
        joint = all(probabilities[:2])
        complete = all(probabilities) and all(count_ok) and scope
        for bucket in ("all", key["language"], key["family"], f"{key['eligible_batches']}-batches",
                       "rare" if key["rare_stratum"] else "regular"):
            stats[bucket].update({"rows": 1, "scope": scope, "pass_given_tag": probabilities[0],
                                  "tag_given_pass": probabilities[1], "both_conditionals": joint,
                                  "pass_base": probabilities[2], "lcm": count_ok[0], "joint_mass": count_ok[1],
                                  "tag_mass": count_ok[2], "pass_mass": count_ok[3], "total_mass": count_ok[4],
                                  "weighted_support": all(count_ok), "complete": complete,
                                  "prose_present": len(rows) > 5, "missing": ident not in predictions})
        grid = worlds[key["group_id"]]
        code = key["language"], key["swapped"]
        if code in grid:
            raise ValueError("duplicate cell")
        grid[code] = joint, complete
    pair_metrics, world_metrics = Counter(), Counter()
    for grid in worlds.values():
        if set(grid) != {("en", 0), ("en", 1), ("uk", 0), ("uk", 1)}:
            raise ValueError("incomplete bilingual world")
        for lang in ("en", "uk"):
            a, b = (grid[lang, arm] for arm in (0, 1))
            pair_metrics.update({"pairs": 1, "both_conditionals_both_arms": a[0] and b[0],
                                 "complete": a[1] and b[1]})
        world_metrics.update({"worlds": 1, "all_conditionals": all(v[0] for v in grid.values()),
                              "complete": all(v[1] for v in grid.values())})
    return {"rows": stats, "pairs": pair_metrics, "worlds": world_metrics}


def example(key):
    return "\n".join((*key["fractions"], " ".join(map(str, key["counts"])), " ".join(key["selected_codes"])))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", required=True, type=Path)
    p.add_argument("--predictions", required=True, type=Path)
    args = p.parse_args()
    print(json.dumps(score(read(args.key), read(args.predictions)), sort_keys=True, indent=2))
