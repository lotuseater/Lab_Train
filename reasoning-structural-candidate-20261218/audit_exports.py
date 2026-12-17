#!/usr/bin/env python3
"""Build and verify exact candidate exports; never mix public dev into training."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
FAMILIES = ("logic", "probability")
SPLITS = ("train_candidate", "public_dev")
EXPECTED = {"logic": (16128, 252, 10752, 5376), "probability": (7680, 480, 6912, 768)}

def normal(prompt):
    return " ".join(unicodedata.normalize("NFKC", prompt).casefold().split())

def parse_original(path):
    open_file = gzip.open if path.suffix == ".gz" else open
    with open_file(path, "rt", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            yield normal(row["prompt"])

def run(out, original):
    combined = {s: [] for s in SPLITS}
    prompts = set()
    ids = set()
    stats = {}
    for family in FAMILIES:
        raw = subprocess.check_output([sys.executable, "-B", str(HERE / family / "generate.py")])
        rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
        counts = Counter(r["split"] for r in rows)
        groups = defaultdict(set)
        coverage = Counter()
        pairs = defaultdict(dict)
        for r in rows:
            assert r["topic"] == family and r["split"] in SPLITS and r["language"] in ("en", "uk")
            p, key = normal(r["problem"]), r["id"]
            assert p and r["answer"].strip() and p not in prompts and key not in ids
            prompts.add(p)
            ids.add(key)
            groups[r["group_id"]].add(r["split"])
            coverage[r["split"], r["language"]] += 1
            combined[r["split"]].append(r)
            if family == "logic":
                # Keep the target and rule count fixed when replacing the extra constraint.
                twin = (r["group_id"], r["language"], r["order"], key.rsplit("-", 1)[-1])
                pairs[twin][r["variant"]] = r
        assert all(len(s) == 1 for s in groups.values())
        for split in SPLITS:
            assert coverage[split, "en"] == coverage[split, "uk"]
        assert (len(rows), len(groups), *[counts[s] for s in SPLITS]) == EXPECTED[family]
        if family == "logic":
            assert len(pairs) == len(rows)//2
            for pair in pairs.values():
                a, b = pair["bridge"], pair["local-control"]
                assert a["answer_exact"]["before"] == b["answer_exact"]["before"] == a["answer_exact"]["after"]
                assert b["answer_exact"]["after"] == [0,1]
                assert a["split"] == b["split"]
                pa, pb = a["problem"], b["problem"]
                assert pa != pb and sum(x != y for x,y in zip(pa.split(". "),pb.split(". "))) == 1
            for split in SPLITS:
                panel = [r for r in rows if r["split"] == split]
                assert {tuple(r["answer_exact"]["before"]) for r in panel} == {(0,), (1,)}
                assert Counter(r["variant"] for r in panel)["bridge"] == len(panel)//2
            structures = {s: {r["family"] for r in rows if r["split"] == s} for s in SPLITS}
            assert not (structures[SPLITS[0]] & structures[SPLITS[1]])
        stats[family] = dict(rows=len(rows), groups=len(groups), splits=dict(counts),
                             raw_sha256=hashlib.sha256(raw).hexdigest())
    if original is not None:
        overlap = sum(p in prompts for p in parse_original(original))
        if overlap:
            raise ValueError(f"{overlap} exact-normalized conflicts with the pinned original bank")
    exports = {}
    for split, rows in combined.items():
        data = "".join(json.dumps(r, ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode("utf-8")
        exports[split] = {"rows": len(rows), "sha256": hashlib.sha256(data).hexdigest()}
        if out:
            (out / f"{split}.jsonl").write_bytes(data)
    return dict(audit="structural-reasoning-v1", families=stats, exports=exports,
                historical_exact_overlap="zero" if original else "not_checked")

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so audit assertions are enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="Optional new output directory")
    p.add_argument("--original-bank", type=Path, help="Optional pinned v2 JSONL or JSONL.gz for exact-normalized overlap checks")
    a = p.parse_args()
    if a.out:
        a.out.mkdir(parents=True, exist_ok=False)
    print(json.dumps(run(a.out, a.original_bank), ensure_ascii=False,sort_keys=True,indent=2))
