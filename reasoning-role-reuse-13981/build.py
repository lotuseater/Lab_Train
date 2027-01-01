"""Same logical worlds and byte lengths. Change only the entity namespace."""

import gzip
import json
import re
from pathlib import Path

here = Path(__file__).resolve().parent
base = here.parent / "reasoning-transfer-13862"


def read(split):
    with gzip.open(base / (split + ".jsonl.gz")) as f:
        return list(map(json.loads, f))


def rename(row, field, other=False):
    rule = row["statements"][row["focus"]][1]
    (old,) = [
        f["who"] for op, f in row["statements"] if op == "r_fact" and (f["trait"] == rule["trait"]) != other
    ]
    new = rule[field]
    assert len(old) == len(new) == 1 and old != new

    def replace(text):
        return re.sub(r"\b" + old + r"\b", new, text)

    r = json.loads(json.dumps(row))
    for op, args in [*r["statements"], r["question"]]:
        if args.get("who") == old:
            args["who"] = new
        assert old not in args.values()
    r["prompt"] = replace(row["prompt"])
    r["formal"] = replace(row["formal"])
    assert len(r["prompt"].encode()) == len(row["prompt"].encode())
    expected = "; ".join(
        op + "(" + ", ".join(args.values()) + ")" for op, args in [*r["statements"], r["question"]]
    )
    assert r["formal"] == expected + " => " + row["answer"] + "."
    r["id"] = ("other-" if other else "reuse-") + field + "-" + r["id"]
    return r


def save(split, rows):
    text = "".join(
        json.dumps(
            dict(r, split="train" if split in ("balanced", "confounded") else split), ensure_ascii=False
        )
        + "\n"
        for r in rows
    )
    (here / (split + ".jsonl.gz")).write_bytes(gzip.compress(text.encode(), mtime=0))


train = read("train")
pair = [r for r in read("held") if r["kind"] == "0"]
assert len(train) == 576 and len(pair) == 128
mixed = [rename(r, "trait2") if int(r["world_id"].split("-")[-1]) % 2 == 0 else r for r in train]
assert sum(r != s for r, s in zip(mixed, train)) == 288
save("confounded", mixed)
save("head", [rename(r, "trait2") for r in pair])
save("body", [rename(r, "trait") for r in pair])


def alternate(r, field):
    return rename(r, field, int(r["world_id"].split("-")[-1]) % 4 >= 2)


balanced = [alternate(r, "trait2") if int(r["world_id"].split("-")[-1]) % 2 == 0 else r for r in train]
save("balanced", balanced)
save("cross", [alternate(r, "trait2") for r in pair])
save("shift", [alternate(r, "trait") for r in pair])
