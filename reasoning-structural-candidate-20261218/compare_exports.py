#!/usr/bin/env python3
"""Verify exact retention and at least threefold expansion from the first candidate."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

SPLITS = ("train_candidate", "public_dev")

def read(path):
    rows = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["id"] in rows:
                raise ValueError(f"Duplicate row id: {r['id']}")
            rows[r["id"]] = r
    return rows

def check(old, new):
    old_groups, new_groups = defaultdict(set), defaultdict(set)
    report = {}
    for split in SPLITS:
        before, after = [read(d / f"{split}.jsonl") for d in (old, new)]
        for row_id, row in before.items():
            if after.get(row_id) != row:
                raise ValueError(f"Original row changed or vanished from {split}: {row_id}")
        for d, bank in ((old_groups, before), (new_groups, after)):
            for row in bank.values():
                d[split, row["topic"]].add(row["group_id"])
        topics = sorted({r["topic"] for r in before.values()})
        for topic in topics:
            n0 = sum(r["topic"] == topic for r in before.values())
            n1 = sum(r["topic"] == topic for r in after.values())
            g0, g1 = [len(d[split, topic]) for d in (old_groups, new_groups)]
            if not (g0 and g1 >= 3*g0 and n1 >= 3*n0):
                raise ValueError(f"Less than 3x for {split}/{topic}: rows {n0}->{n1}, groups {g0}->{g1}")
            report[f"{split}/{topic}"] = {"rows": [n0,n1], "groups": [g0,g1]}
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    args = p.parse_args()
    print(json.dumps(check(args.before,args.after),ensure_ascii=False,sort_keys=True,indent=2))
