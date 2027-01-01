"""Build controlled training arms on the pinned #478 word training split."""

import gzip
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from itertools import pairwise
from pathlib import Path

assert __debug__
src, dest, solve = sys.argv[1:]
raw = Path(src).read_bytes()
assert (
    hashlib.sha256(gzip.decompress(raw)).hexdigest()
    == "8b2eec2a2e73f8176ba4a5524a6cb522d5411b3869f360041087101c023a33d6"
)
rows = list(map(json.loads, gzip.decompress(raw).splitlines()))
assert all(r["split"] == "train" for r in rows)
pairs = [
    i
    for i, r in enumerate(rows)
    if r.get("family", "").startswith("rule-cue") and r["wording"]["language"] == "en"
]
assert len(pairs) == 192
traits = sorted(
    {f["trait"] for i in pairs for op, f in rows[i]["statements"] if op == "r_fact"}
)


def modify(r, j):
    r = deepcopy(r)
    parts = r["prompt"].encode()
    ends = [0, *r["statement_ends"], r["question_end"]]
    text = [parts[a:b].decode() for a, b in pairwise(ends)]
    name = r["question"][1]["who"]
    new = random.Random(14128 + j).choice([w for w in traits if w not in r["formal"]])
    if j % 4 < 2:
        k, f = next(
            (k, f) for k, (op, f) in enumerate(r["statements"]) if f.get("who") == name
        )
    else:
        k, f = -1, r["question"][1]
    text[k], n = re.subn(r"\b" + f["trait"] + r"\b", new, text[k])
    assert n == 1
    f["trait"] = new
    r["prompt"] = "".join(text) + parts[ends[-1] :].decode()
    r["statement_ends"] = [len("".join(text[:i]).encode()) for i in range(1, len(text))]
    r["question_end"] = len("".join(text).encode())
    r["answer"] = "unknown"
    r["formal"] = (
        "; ".join(
            op
            + "("
            + ", ".join(f[key] for key in ("who", "trait", "trait2") if key in f)
            + ")"
            for op, f in r["statements"] + [r["question"]]
        )
        + " => unknown."
    )
    r["id"] = "gap14128/" + r["id"]
    r["family"] = "unlinked" if k >= 0 else "absent"
    r.pop("depth", None)
    r["wording"]["writer"] = "program:gap14128"
    return r


pool = [r for r in rows if r["answer"] == "unknown"]
for arm in ("base", "repeat", "en", "both"):
    out = deepcopy(rows)
    for j, i in enumerate(pairs):
        a, b = rows[i : i + 2]
        assert b["wording"]["language"] == "uk" and a["formal"] == b["formal"]
        if arm == "repeat":
            out[i] = deepcopy(pool[j % len(pool)])
            out[i]["id"] = f"repeat14128/{j}/" + out[i].get("id", "row")
        if arm in ("en", "both"):
            flip = arm == "both" and (j // 4 + j % 2) % 2 == 1
            out[i] = modify(b if flip else a, j)
            out[i + 1] = a if flip else b
    assert len({r.get("id", k) for k, r in enumerate(out)}) == 1024
    assert len({r["prompt"] for r in out}) == (832 if arm == "repeat" else 1024)
    assert sum(r["answer"] == "unknown" for r in out) == (91 if arm == "base" else 283)
    for r in out:
        if r.get("id", "").startswith("gap14128/"):
            text = r["prompt"].encode()
            assert text[r["question_end"] - 1] == 63 and all(
                text[i - 1] == 46 for i in r["statement_ends"]
            )
    changed = [out[i] for i in pairs]
    got = subprocess.check_output(
        [solve], input="".join(r["formal"] + "\n" for r in changed), text=True
    )
    assert got.splitlines() == [r["answer"] for r in changed]
    path = Path(dest) / arm
    path.mkdir(parents=True, exist_ok=True)
    payload = (
        raw
        if arm == "base"
        else gzip.compress(
            "".join(json.dumps(r, sort_keys=True) + "\n" for r in out).encode(), mtime=0
        )
    )
    (path / "train.jsonl.gz").write_bytes(payload)
    print(
        arm,
        hashlib.sha256(payload).hexdigest(),
        Counter(r["wording"]["language"] for r in out if r["answer"] == "unknown"),
    )
