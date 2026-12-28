"""Score graph verdicts and blinded, manually adjudicated prose criteria."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re


ANSWERS = {
    "en": {x: x for x in ("true", "false", "unknown")},
    "uk": {"істина": "true", "хиба": "false", "невідомо": "unknown"},
}


def read(path):
    fopen = gzip.open if path.suffix == ".gz" else open
    with fopen(path, "rt", encoding="utf8") as file:
        return [json.loads(line) for line in file]


def index(rows):
    keyed = {row["id"]: row for row in rows}
    if len(keyed) != len(rows):
        raise ValueError("duplicate ID")
    return keyed


def score(keys, outputs, prose=False):
    keys = index(keys)
    outputs = index(outputs)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected output ID")
    by_stratum, by_world, grid = defaultdict(Counter), defaultdict(dict), defaultdict(dict)
    for ident, key in keys.items():
        made = outputs.get(ident)
        missing = made is None
        labels = {}
        if prose:
            grades = made["criteria"] if made else [False] * 3
            conflict = made["critical_error"] if made else False
            if (len(grades) != 3 or any(type(value) is not bool for value in grades)
                    or type(conflict) is not bool):
                raise ValueError(f"expected three booleans and critical_error for {ident}")
            correct = all(grades) and not conflict
            labels = {"criteria_passed": sum(grades), "critical_errors": conflict}
        else:
            answer = made["answer"] if made else ""
            first = next((line.strip() for line in answer.splitlines() if line.strip()), "")
            normalized = re.sub(r"[.!]+$", "", first.casefold()).strip(" «»\"")
            guess = ANSWERS[key["language"]].get(normalized)
            correct = guess == key["verdict"]
            labels = {"invalid_verdict": guess is None and not missing}
            cell = tuple(key["cell"])
            grid[key["group_id"], key["language"]][cell] = correct
        language = key["language"]
        by_world[key["group_id"]][ident] = correct
        for stratum in {"all", language, f"{key['family']}/{language}"}:
            by_stratum[stratum].update({"rows": 1, "fully_correct": correct, "missing": missing, **labels})
    pairs = Counter()
    for cells in grid.values():
        for (branch, fact, swap, sign), right in cells.items():
            if swap == 0:
                pairs.update({"binding_pairs": 1, "both_sides_correct": right and cells[branch, fact, 1, sign]})
    return {"rows": by_stratum, "world_count": len(by_world),
            "complete_worlds": sum(all(rows.values()) for rows in by_world.values()),
            "world_pass": {name: all(rows.values()) for name, rows in by_world.items()}, "pairs": pairs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keys", required=True, type=Path)
    parser.add_argument("--outputs", required=True, type=Path)
    parser.add_argument("--prose", action="store_true")
    args = parser.parse_args()
    print(json.dumps(score(read(args.keys), read(args.outputs), args.prose), indent=2, sort_keys=True))
