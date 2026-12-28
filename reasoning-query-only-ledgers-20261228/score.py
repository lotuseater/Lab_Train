"""Score normalized labels, all pairs, triplets, and complete bilingual worlds."""

import argparse
from collections import Counter, defaultdict
import gzip
from itertools import combinations
import json
from pathlib import Path
import unicodedata


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    keyed = {row["id"]: row for row in rows}
    if len(keyed) != len(rows):
        raise ValueError("duplicate ID")
    return keyed


def score(keys, predictions):
    keys, observed = index(keys), index(predictions)
    if observed.keys() - keys.keys():
        raise ValueError("unexpected prediction ID")
    strata, cells, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, key in keys.items():
        answer = observed.get(ident, {}).get("answer", "")
        line = next((line.strip() for line in answer.splitlines() if line.strip()), "")
        guessed = unicodedata.normalize("NFC", line).casefold().strip(' «»".!')
        correct = guessed == key["label"]
        for name in ("all", key["language"], key["verdict"], f"target/{key['target']}"):
            strata[name].update(
                rows=1,
                correct=correct,
                missing=ident not in observed,
                exact=answer.strip() == key["label"],
            )
        cell = cells[key["group_id"], key["language"], key["layout"]]
        if key["verdict"] in cell:
            raise ValueError("duplicate verdict in triplet")
        cell[key["verdict"]] = correct, guessed
        worlds[key["group_id"]].append(correct)
    trips, pairs, order = Counter(), defaultdict(Counter), Counter()
    if any(len(rows) != 12 for rows in worlds.values()):
        raise ValueError("incomplete world")
    for (group, language, layout), cell in cells.items():
        if set(cell) != {"true", "false", "unknown"}:
            raise ValueError("incomplete triplet")
        trips.update(triplets=1, correct=all(ok for ok, _ in cell.values()))
        for left, right in combinations(sorted(cell), 2):
            a, b = cell[left], cell[right]
            pairs[f"{left}/{right}"].update(
                pairs=1, both_correct=a[0] and b[0], output_changed=a[1] != b[1]
            )
        if layout == 0:
            paired = cells[group, language, 1]
            for verdict, current in cell.items():
                order.update(
                    pairs=1,
                    both_correct=current[0] and paired[verdict][0],
                    output_changed=current[1] != paired[verdict][1],
                )
    return {
        "rows": strata,
        "query_pairs": pairs,
        "triplets": trips,
        "order_pairs": order,
        "worlds": len(worlds),
        "complete_worlds": sum(all(rows) for rows in worlds.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            score(read(args.key), read(args.predictions)), sort_keys=True, indent=2
        )
    )
