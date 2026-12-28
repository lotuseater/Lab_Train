"""Score numeric value and exact payment IDs across multiplicity controls."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from build import FANOUT, read


def index(rows):
    indexed = {row["id"]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError("duplicate ID")
    return indexed


def score(keys, outputs):
    keys, outputs = index(keys), index(outputs)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected prediction ID")
    strata, cells, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, key in keys.items():
        output = outputs.get(ident, {}).get("answer", "")
        lines = [line.strip() for line in output.splitlines() if line.strip()]
        amount, ids = (lines + [""] * 2)[:2]
        value = (
            bool(re.fullmatch(r"[0-9]{1,8}", amount)) and int(amount) == key["amount"]
        )
        support = sorted(ids.upper().split()) == key["support"]
        full = value and support
        for name in (
            "all",
            key["language"],
            f"fanout/{key['fanout']}",
            f"new/{int(key['new_payment'])}",
            f"duplicate/{int(key['duplicate'])}",
        ):
            strata[name].update(
                rows=1,
                amount=value,
                support=support,
                complete=full,
                missing=ident not in outputs,
            )
        cell = cells[key["group_id"], key["language"]]
        coord = key["fanout"], key["new_payment"], key["duplicate"]
        if coord in cell:
            raise ValueError("duplicate condition")
        cell[coord] = full
        worlds[key["group_id"]].append(full)
    pairs = defaultdict(Counter)
    for cell in cells.values():
        for fan in FANOUT:
            for new in (False, True):
                pairs["duplicate"].update(
                    pairs=1, both_correct=cell[fan, new, False] and cell[fan, new, True]
                )
                for dup in (False, True):
                    if fan:
                        pairs[f"fanout/0-to-{fan}"].update(
                            pairs=1,
                            both_correct=cell[0, new, dup] and cell[fan, new, dup],
                        )
                    if not new:
                        pairs["new_payment"].update(
                            pairs=1,
                            both_correct=cell[fan, False, dup] and cell[fan, True, dup],
                        )
    if any(len(values) != 32 for values in worlds.values()):
        raise ValueError("incomplete bilingual world")
    return {
        "rows": strata,
        "pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(values) for values in worlds.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    report = score(read(args.key), read(args.predictions))
    print(json.dumps(report, sort_keys=True, indent=2))
