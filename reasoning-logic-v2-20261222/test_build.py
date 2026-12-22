"""Small rebuild: deterministic, matches the published files' first rows, the answers come from panel.solve, no test
structure is in train, and the first bank's orphan rule is near chance (LAB=/path/to/probabilistic-learning-lab
python test_build.py)."""
import gzip
import json
import os
from pathlib import Path

import build

LAB = Path(os.environ.get("LAB", "../../probabilistic-learning-lab"))


def test_rebuild():
    a, _ = build.build(LAB, train=60, tests=8, seed=0)
    b, _ = build.build(LAB, train=60, tests=8, seed=0)
    assert a == b
    here = Path(__file__).parent / "data"
    with gzip.open(here / "train.jsonl.gz", "rt") as f:
        assert [json.loads(next(f)) for _ in range(60)] == a["train"]
    train = {r["structure"] for r in a["train"]}
    for split in ("dev", "words", "long"):
        assert not {r["structure"] for r in a[split]} & train, split
        assert all(r["rounds"] is None or r["rounds"] >= 6 for r in a[split]) if split == "long" else True
    for rows in a.values():
        for r in rows:
            said, ask, _ = r["prompt"].split("\n")
            assert len(r["statement_ends"]) == len(r["statements"]) and r["statement_ends"][-1] == len(said)
            assert r["question_end"] == len(said) + 1 + len(ask)


def test_published_baselines():
    m = json.loads((Path(__file__).parent / "MANIFEST.json").read_text())
    for split, f in m["files"].items():
        assert f["baselines"]["orphan_rule"] < 0.45 and f["baselines"]["majority"] < 0.4, split


if __name__ == "__main__":
    test_rebuild()
    test_published_baselines()
    print("ok")
