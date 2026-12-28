"""Score timetable counts, complete lists and controlled pairs."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re

from build import GRID, LANGS


def read(path):
    fopen = gzip.open if path.suffix == ".gz" else open
    with fopen(path, "rt", encoding="utf8") as f:
        return [json.loads(line) for line in f]


def index(rows):
    data = {row["id"]: row for row in rows}
    if len(data) != len(rows):
        raise ValueError("duplicate ID")
    return data


def minutes(line):
    if line in {"-", "—"}:
        return []
    if re.fullmatch(r"\d{1,4}(?:[ ,]+\d{1,4})*", line):
        values = list(map(int, re.split(r"[ ,]+", line)))
        if values == sorted(set(values)):
            return values
    return None


def score(keys, predictions):
    keys = index(keys)
    observations = index(predictions)
    if observations.keys() - keys.keys():
        raise ValueError("unexpected answer ID")
    rows, by_world = defaultdict(Counter), defaultdict(dict)
    for ident, key in keys.items():
        answer = observations.get(ident, {}).get("answer", "")
        lines = [s.strip() for s in answer.splitlines() if s.strip()]
        count, after, before = (lines+[""]*3)[:3]
        count_ok = count == str(len(key["allowed"]))
        allowed_ok = minutes(after) == key["allowed"]
        joint_ok = minutes(before) == key["joint"]
        full = count_ok and allowed_ok and joint_ok
        cell = (key["language"], *key["cell"])
        if cell in by_world[key["group_id"]]:
            raise ValueError("repeated contrast")
        by_world[key["group_id"]][cell] = full
        for name in ("all", key["family"], key["language"], "empty" if not key["allowed"] else "nonempty"):
            rows[name].update({"rows": 1, "count": count_ok, "allowed_times": allowed_ok,
                               "pre_break_coincidences": joint_ok, "complete": full,
                               "prose_present": len(lines)>3, "missing": ident not in observations})
    worlds, pairs = Counter(), defaultdict(Counter)
    for grid in by_world.values():
        if set(grid) != {(lang, *cell) for lang in LANGS for cell in GRID}:
            raise ValueError("incomplete bilingual group")
        worlds.update({"worlds": 1, "complete": all(grid.values())})
        for (lang, swap, end), full in grid.items():
            if swap == 0:
                pairs["active_break"].update({"pairs": 1, "both_complete": full and grid[lang, 1, end]})
            if end == 0:
                pairs["closing_endpoint"].update({"pairs": 1, "both_complete": full and grid[lang, swap, 1]})
    return {"rows": rows, "pairs": pairs, "worlds": worlds}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    p.add_argument("--predictions", type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(score(read(args.key), read(args.predictions)), sort_keys=True, indent=2))
