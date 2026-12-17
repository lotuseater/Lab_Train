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
V2_ROWS = 36309
V2_SHA256 = "cd19de7f91143f42d21f6de512f2aab8dce60af1ef9c8ecd8cc57cdb96b6b335"
EXPECTED = {"logic": (16128, 252, 10752, 5376), "probability": (7680, 480, 6912, 768)}

def normal(prompt):
    return " ".join(unicodedata.normalize("NFKC", prompt).casefold().split())

def audit_original(path, prompts, expected_sha=V2_SHA256, expected_rows=V2_ROWS):
    """Hash the actual uncompressed bytes inspected; refuse an empty or wrong bank."""
    open_file = gzip.open if path.suffix == ".gz" else open
    h = hashlib.sha256()
    rows = overlap = 0
    with open_file(path, "rb") as f:
        for line in f:
            h.update(line)
            row = json.loads(line)
            prompt = normal(row["prompt"])
            if not prompt:
                raise ValueError("Pinned original bank contains an empty prompt")
            rows += 1
            overlap += prompt in prompts
    if rows != expected_rows or h.hexdigest() != expected_sha:
        raise ValueError(f"Wrong original bank: expected {expected_rows} rows and SHA-256 {expected_sha}; "
                         f"read {rows} rows and SHA-256 {h.hexdigest()}")
    if overlap:
        raise ValueError(f"{overlap} exact-normalized conflicts with the pinned original bank")
    return {"rows": rows, "uncompressed_sha256": h.hexdigest()}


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
    original_receipt = audit_original(original, prompts) if original is not None else None
    exports = {}
    for split, rows in combined.items():
        data = "".join(json.dumps(r, ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode("utf-8")
        exports[split] = {"rows": len(rows), "sha256": hashlib.sha256(data).hexdigest()}
        if out:
            (out / f"{split}.jsonl").write_bytes(data)
    result = dict(audit="structural-reasoning-v1", families=stats, exports=exports,
                  historical_exact_overlap="zero" if original_receipt else "not_checked")
    if original_receipt:
        result["original_bank"] = original_receipt
    return result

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
