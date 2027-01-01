"""Rephrase #480 held unknowns with the direct question. No training use."""

import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

assert __debug__
bank = Path(sys.argv[1])
solver = sys.argv[2]


def read(split):
    with gzip.open(bank / (split + ".jsonl.gz")) as f:
        return list(map(json.loads, f))


seen = {
    r["prompt"]
    for p in bank.glob("*.jsonl.gz")
    if p.name.split(".")[0] not in {"gap", "broken"}
    for r in read(p.name.split(".")[0])
}
for parent, name in (("missing", "gap"), ("partial", "broken")):
    rows = read(parent)
    assert len(rows) == 64
    for r, d in zip(rows, read("direct"), strict=True):
        assert r["world_id"] == d["world_id"] and r["wording"] == d["wording"]
        assert r["question"][1]["who"] == d["question"][1]["who"]
        assert r["answer"] == "unknown"
        text = r["prompt"].encode()[: r["statement_ends"][-1]]
        query = (
            d["prompt"].encode()[d["statement_ends"][-1] : d["question_end"]].decode()
        )
        trait = d["question"][1]["trait"]
        assert query.count(trait) == 1
        query = query.replace(trait, r["question"][1]["trait"])
        text += query.encode()
        r["prompt"] = (text + d["prompt"].encode()[d["question_end"] :]).decode()
        r["question_end"] = len(text)
        r["id"] = r["id"].replace("/" + parent + "/", "/" + name + "/")
        r["split"] = name
        assert r["prompt"] not in seen and text.endswith(b"?")
        seen.add(r["prompt"])
    got = subprocess.check_output(
        [solver], input="".join(r["formal"] + "\n" for r in rows), text=True
    )
    assert got.splitlines() == ["unknown"] * len(rows)
    raw = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode()
    print(name, len(rows), hashlib.sha256(raw).hexdigest())
    (bank / (name + ".jsonl.gz")).write_bytes(gzip.compress(raw, mtime=0))
