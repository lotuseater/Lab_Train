"""Counterbalance the polarity of both implications in #562 plain worlds."""

import gzip
import json
import sys
from pathlib import Path

out = Path("swap")
out.mkdir(exist_ok=True)
with gzip.open(sys.argv[1]) as f:
    rows = [r for r in map(json.loads, f) if r["header"] == "plain"]
assert len(rows) == 36
for r in rows:
    parts = []
    start = 0
    raw = r["prompt"].encode()
    for j, ((op, v), end) in enumerate(
        zip(r["statements"], r["statement_ends"], strict=True)
    ):
        segment = raw[start:end].decode()
        if op in ("r_if", "r_ifnot"):
            pair = (
                ("has the", "does not have the")
                if r["language"] == "en"
                else ("має значок", "не має значка")
            )
            old, new = pair if op == "r_if" else pair[::-1]
            assert segment.count(old) == 1
            segment = segment.replace(old, new)
            r["statements"][j][0] = "r_ifnot" if op == "r_if" else "r_if"
        parts.append(segment)
        start = end
        r["statement_ends"][j] = len("".join(parts).encode())
    r["prompt"] = "".join(parts) + raw[start:].decode()
    assert len(r["prompt"].encode()) == len(raw)
    r["answer"] = {"true": "false", "false": "true", "unknown": "unknown"}[r["answer"]]
    r["formal"] = (
        "; ".join(
            f"{op}({v.get('who', v['trait'])}, {v.get('trait2', v['trait'])})"
            for op, v in r["statements"]
        )
        + f"; q_logic({r['question'][1]['who']}, {r['question'][1]['trait']}) => {r['answer']}."
    )
    r["id"] += "/swap"
    rules = {v["trait"]: op for op, v in r["statements"] if op.startswith("r_if")}
    trait = next(
        v["trait"]
        for op, v in r["statements"]
        if op == "r_fact" and v["who"] == r["question"][1]["who"]
    )
    assert {"r_if": "true", "r_ifnot": "false", None: "unknown"}[rules.get(trait)] == r[
        "answer"
    ]
with gzip.open("swap/dev.jsonl.gz", "wb") as f:
    for row in rows:
        f.write((json.dumps(row, sort_keys=True) + "\n").encode())
