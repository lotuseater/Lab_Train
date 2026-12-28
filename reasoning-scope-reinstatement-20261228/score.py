"""Score authorized IDs, amount and active directive provenance."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re

from build import read_facts


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate ID")
    return result


def encode(included, total, support):
    return f"{' '.join(included) or '-'}\n{total}\n{' '.join(support)}"


def score(keys, predictions):
    keys, outputs = index(keys), index(predictions)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected prediction ID")
    metrics, triplets, worlds = (
        defaultdict(Counter),
        defaultdict(dict),
        defaultdict(list),
    )
    for ident, k in keys.items():
        output = outputs.get(ident, {}).get("answer", "")
        lines = [x.strip() for x in output.splitlines() if x.strip()]
        ids, amount, support = (lines + [""] * 3)[:3]
        inclusion = (
            ids in ("-", "—")
            if not k["included"]
            else ids.upper().split() == k["included"]
        )
        value = bool(re.fullmatch(r"[0-9]{1,8}", amount)) and int(amount) == k["total"]
        provenance = support.upper().split() == k["support"]
        exact = inclusion and value and provenance
        name = "reinstatement" if k["phase"] == 2 and k["final"][0] else "other"
        for bucket in ("all", k["language"], f"phase/{k['phase']}", name):
            metrics[bucket].update(
                rows=1,
                included=inclusion,
                amount=value,
                support=provenance,
                complete=exact,
                missing=ident not in outputs,
            )
        triplets[k["group_id"], k["language"], *k["final"]][k["phase"]] = exact
        worlds[k["group_id"]].append(exact)
    pairs = defaultdict(Counter)
    for (_, _, a, b), cell in triplets.items():
        if set(cell) != {0, 1, 2}:
            raise ValueError("incomplete phase triplet")
        pairs["middle_to_late"].update(pairs=1, both_correct=cell[1] and cell[2])
        group = "reinstatement" if a else "no_reinstatement"
        pairs[group].update(pairs=1, both_correct=cell[1] and cell[2])
    if any(len(rows) != 24 for rows in worlds.values()):
        raise ValueError("incomplete world")
    return {
        "rows": metrics,
        "middle_late_pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(x) for x in worlds.values()),
    }


def stale_veto(keys, prompts):
    indexed = index(keys)
    output = []
    for row in prompts:
        key = indexed[row["id"]]
        values, notices, cutoff, ids = read_facts(
            row["prompt"], "held", key["language"]
        )
        blocked = {
            ident for ident, t, _, keep, _ in notices if t <= cutoff and not keep
        }
        kept = [ident for ident in key["included"] if ident not in blocked]
        output.append(
            {
                "id": row["id"],
                "answer": encode(kept, sum(values[i] for i in kept), key["support"]),
            }
        )
    return score(keys, output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--predictions", type=Path)
    source.add_argument("--stale-veto", type=Path)
    args = p.parse_args()
    keys = read(args.key)
    report = (
        score(keys, read(args.predictions))
        if args.predictions
        else stale_veto(keys, read(args.stale_veto))
    )
    print(json.dumps(report, indent=2, sort_keys=True))
