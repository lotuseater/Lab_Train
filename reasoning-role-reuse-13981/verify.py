"""Validate each arm independently. Set SOLVE to the Lab solve_fields binary."""

import gzip
import json
import os
import subprocess
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent


def rows(p):
    with gzip.open(p) as f:
        return list(map(json.loads, f))


base = here.parent / "reasoning-transfer-13862"
train = rows(base / "train.jsonl.gz")
pair = [r for r in rows(base / "held.jsonl.gz") if r["kind"] == "0"]
for key in ["confounded", "balanced", "head", "body", "cross", "shift"]:
    data = rows(here / (key + ".jsonl.gz"))
    ref = train if key in ("confounded", "balanced") else pair
    assert len({r["id"] for r in data}) == len(data)
    assert not {r["prompt"] for r in data} & {r["prompt"] for r in (pair if ref is train else train)}
    counts = Counter()
    for src, r in zip(ref, data, strict=True):
        assert all(
            r[k] == src[k] for k in ["answer", "language", "statement_ends", "question_end", "world_id"]
        )
        assert len(src["prompt"].encode()) == len(r["prompt"].encode())
        changed = sum(a != b for a, b in zip(src["prompt"], r["prompt"], strict=True))
        person, feature = r["question"][1].values()
        facts = {f["who"]: f["trait"] for op, f in r["statements"] if op == "r_fact"}
        assert len(facts) == 2
        initial = facts[person]
        rule = r["statements"][r["focus"]][1]
        if changed:
            assert changed in (1, 2)
            target = rule["trait"] if key in ("body", "shift") else rule["trait2"]
            assert target in facts
            counts[r["language"], person == target, r["answer"]] += 1
        # Independent check on this one-hop subset.
        result = "unknown"
        for op, f in r["statements"]:
            if op in ("r_if", "r_ifnot") and f["trait"] == initial and f["trait2"] == feature:
                result = "true" if op == "r_if" else "false"
        assert result == r["answer"]
    if key in ("balanced", "cross", "shift"):
        for lang in ("en", "uk"):
            for y in ("true", "false", "unknown"):
                assert counts[lang, True, y] == counts[lang, False, y] > 0
    programs = "".join(r["formal"].split(" =>")[0] + "\n" for r in data)
    answers = subprocess.check_output([os.environ["SOLVE"]], input=programs, text=True)
    assert answers.splitlines() == [r["answer"] for r in data]
    print(key, len(data), counts.total())
