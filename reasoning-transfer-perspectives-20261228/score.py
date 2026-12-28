"""Score free three-line answers by requested code, signed change, and final stock."""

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


def parse(answer):
    lines = answer.strip().replace("−", "-").splitlines() if isinstance(answer, str) else []
    if len(lines) != 3:
        return None, None, None
    actor, change, stock = (line.strip() for line in lines)
    return (
        actor if re.fullmatch(r"[A-Z][0-9]", actor) else None,
        int(change) if re.fullmatch(r"[+-][1-9][0-9]{0,5}", change) else None,
        int(stock) if re.fullmatch(r"[0-9]{1,6}", stock) else None,
    )


def score(keys, predictions):
    keyed = {key["id"]: key for key in keys}
    if len(keyed) != len(keys):
        raise ValueError("duplicate key ID")
    observed = {}
    for row in predictions:
        identifier = row["id"]
        if identifier not in keyed or identifier in observed:
            raise ValueError(f"unexpected or duplicate prediction: {identifier}")
        observed[identifier] = parse(row["answer"])
    results, grids = defaultdict(Counter), defaultdict(dict)
    worlds, pairs = defaultdict(dict), defaultdict(Counter)
    for key in keys:
        identifier = key["id"]
        actor, delta, total = observed.get(identifier, (None, None, None))
        checks = (actor == key["actor"], delta == key["delta"], total == key["total"])
        category = key["control"] or "paired"
        language = key["language"]
        for name in ((category, "all"), (category, language)):
            results["/".join(name)].update({
                "rows": 1, "actor": checks[0], "signed_change": checks[1], "final_stock": checks[2],
                "joint": all(checks), "missing": identifier not in observed,
                "invalid": identifier in observed and None in (actor, delta, total),
            })
        grid = grids[category, key["group_id"], language]
        cell = tuple(key["cell"])
        if cell in grid:
            raise ValueError("duplicate paired cell")
        grid[cell] = all(checks)
    for (category, group, language), grid in grids.items():
        expected = set(product(range(2), repeat=3)) if category == "paired" else {(0, 0, 0), (0, 0, 1)}
        if set(grid) != expected:
            raise ValueError("incomplete group")
        worlds[category, group][language] = all(grid.values())
        for axis, name in enumerate(("focal_reversal", "distractor_reversal", "perspective")):
            for cell, correct in grid.items():
                opposite = (*cell[:axis], 1, *cell[axis + 1:])
                if cell[axis] == 0 and opposite in grid:
                    pairs[f"{category}/{language}/{name}"].update(
                        {"pairs": 1, "both_joint": correct and grid[opposite]})
    world_results = defaultdict(Counter)
    for (category, _), languages in worlds.items():
        if set(languages) != {"en", "uk"}:
            raise ValueError("incomplete bilingual world")
        world_results[category].update({"worlds": 1, "complete": all(languages.values())})
    return {"rows": results, "pairs": pairs, "worlds": world_results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(list(read(args.key)), read(args.predictions)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
