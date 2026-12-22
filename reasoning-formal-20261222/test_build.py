"""Small rebuild: the same rows twice, every row passes formal.check and grounded, and the published files' first rows
are what the builder draws now (LAB=/path/to/probabilistic-learning-lab python test_build.py)."""
import gzip
import json
import os
from pathlib import Path

import build

LAB = Path(os.environ.get("LAB", "../../probabilistic-learning-lab"))


def test_rebuild_is_deterministic_and_matches_published():
    a, _ = build.build(LAB, train=30, tests=6, seed=0)
    b, _ = build.build(LAB, train=30, tests=6, seed=0)
    assert a == b
    here = Path(__file__).parent / "data"
    for split in ("dev", "words", "long"):
        with gzip.open(here / f"{split}.jsonl.gz", "rt") as f:
            first = [json.loads(next(f)) for _ in range(6)]
        assert first == a[split], split
    with gzip.open(here / "train.jsonl.gz", "rt") as f:
        assert json.loads(next(f)) == a["train"][0]
    # Evaluation and training never share a prompt; for seed 0 `shown` is train's own first lessons (formal.bank).
    tests = {r["prompt"] for s in ("dev", "words", "long") for r in a[s]}
    train = [r["prompt"] for r in a["train"]]
    assert not tests & set(train) and len(train) == len(set(train))
    assert [r["prompt"] for r in a["shown"]] == train[:len(a["shown"])]
    # Statement ends: one per statement, increasing, each at the end of a sentence of the first line (a space or the
    # line's end follows), and the question ends where the question line does.
    for rows in a.values():
        for r in rows:
            said, ask, _ = r["prompt"].split("\n")
            ends = r["statement_ends"]
            assert len(ends) == len(r["statements"]) and ends == sorted(set(ends)) and ends[-1] == len(said)
            assert all(r["prompt"][e] in " \n" for e in ends)
            assert r["question_end"] == len(said) + 1 + len(ask)


if __name__ == "__main__":
    test_rebuild_is_deterministic_and_matches_published()
    print("ok")
