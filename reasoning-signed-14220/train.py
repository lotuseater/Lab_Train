"""Alternative train-only renderings of the same #556 Ukrainian rules."""

import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

source = Path(sys.argv[1])
assert (
    hashlib.sha256(source.read_bytes()).hexdigest()
    == "1d943753a602c7df9839eb650bd192b247f0802e78e08018f0ad099d99f14fb9"
)


def read(p):
    with gzip.open(p) as f:
        return list(map(json.loads, f))


train = read(source)
for arm in ("base", "badge", "varied"):
    out = Path(arm)
    out.mkdir(exist_ok=True)
    changes = Counter()
    rows = []
    for r in train:
        if (
            arm == "base"
            or r["wording"]["language"] != "uk"
            or not any(op == "r_if" for op, _ in r["statements"])
        ):
            rows.append(r)
            continue
        text = ""
        ends = []
        start = 0
        prompt = r["prompt"].encode()
        for (op, v), end in zip(r["statements"], r["statement_ends"], strict=True):
            line = prompt[start:end].decode().strip()
            start = end
            if op in ("r_if", "r_ifnot"):
                a, b = v["trait"], v["trait2"]
                pred = "не має значка" if op == "r_ifnot" else "має значок"
                form = 0 if arm == "badge" else (changes[op] % 3)
                changes[op] += 1
                line = [
                    f"Хто має значок {a}, той {pred} {b}.",
                    f"Людина зі значком {a} {pred} {b}.",
                    f"Якщо в когось є значок {a}, то ця особа {pred} {b}.",
                ][form]
            text += (" " if text else "") + line
            ends.append(len(text.encode()))
        text += prompt[start:].decode()
        row = dict(
            r,
            prompt=text,
            statement_ends=ends,
            question_end=r["question_end"] + ends[-1] - start,
        )
        assert (
            row["prompt"].encode()[row["question_end"] :] == prompt[r["question_end"] :]
        )
        rows.append(row)
    assert arm == "base" or changes == Counter(r_if=192, r_ifnot=192)
    assert len({r["prompt"] for r in rows}) == 1024
    assert all(
        a["formal"] == b["formal"] and a["answer"] == b["answer"]
        for a, b in zip(train, rows, strict=True)
    )
    (out / "train.jsonl.gz").write_bytes(
        gzip.compress(
            "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode(),
            mtime=0,
        )
    )
    print(arm, changes)
