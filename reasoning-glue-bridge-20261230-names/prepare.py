"""Rename one entity across facts and queries, without changing labels."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "reasoning-glue-bridge-20261230" / "native"
PINS = {"train": "2409d8370730ff2b983c11eec992ec8e426294779391955cfe9338046c085af3",
        "dev": "f3a64b3ad6bdd1301c11342d767fe7bc1f561e26f5446c98337fe659e9524eb5"}
TRAIN = dict(one3=["Sue"], one4=["Suzy"], many3="Sue Uma Ivo Roy".split(),
             many4="Suzy Ulla Ivar Rory".split(), mixed="Sue Ulla Ivo Rory".split())
TEST = dict(familiar=["Sue"] * 8, short="Paz Ned Kim Bob Dan Sam Liz Gus".split(),
            long="Zara Milo Tara Otis Theo Emma Joan Jack".split())


EXTRA = dict(five="Oscar Anita Cecil Doris Hazel Julia Wendy Alvin".split(),
             six="Arthur Carlos Bianca Esther Vivian Martin Daniel Harold".split())


def source(split):
    data = (SOURCE / (split + ".jsonl")).read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[split]:
        raise ValueError("source mismatch " + split)
    return list(map(json.loads, data.splitlines()))


def renamed(row, old, new, key):
    if row["subject"] != "logic" or old == new:
        return row
    prompt = row["prompt"]
    assert new not in prompt and new not in row["formal"]
    assert prompt.count(old) == row["formal"].count(old) >= 1
    def move(end):
        return len(prompt[:end].replace(old, new))
    r = dict(row, id=key + "-" + row["id"], prompt=prompt.replace(old, new),
             formal=row["formal"].replace(old, new),
             statement_ends=list(map(move, row["statement_ends"])),
             question_end=move(row["question_end"]))
    assert all(r["prompt"][i-1] == "." for i in r["statement_ends"])
    assert r["prompt"][r["question_end"]-1:] == "?\nAnswer:"
    for field in ("prompt", "formal"):
        assert r[field].replace(new, old) == row[field]
    return r


def encode(rows):
    return "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows).encode()


def prepare(root, write):
    train, dev = source("train"), source("dev")
    logic = [r for r in dev if r["subject"] == "logic"]
    assert len(logic) == 8 and len(train) == 72 and len(dev) == 24
    words = [renamed(row, "Jill", name, key) for key, names in TEST.items()
             for row, name in zip(logic, names, strict=True)]
    extra = [renamed(row, "Jill", name, key) for key, names in EXTRA.items()
             for row, name in zip(logic, names, strict=True)]
    assert len(words) == 24 and len(extra) == 16
    for arm, names in TRAIN.items():
        # Every third source item is logic. Assign each name a complete
        # true/false/unknown triple at a time, twice for four-name arms.
        rows = [renamed(r, "Sue", names[(i // 9) % len(names)], arm)
                for i, r in enumerate(train)]
        for name in names:
            assert sorted(r["answer"] for r in rows if name in r["prompt"]) == (
                ["false"] * (8 // len(names)) + ["true"] * (8 // len(names))
                + ["unknown"] * (8 // len(names)))
        for name in TEST["short"] + TEST["long"] + EXTRA["five"] + EXTRA["six"] + ["Jill"]:
            assert all(name not in r["prompt"] for r in rows)
        for field in ("id", "prompt"):
            assert len({r[field] for r in rows + dev + words + extra}) == 136
        out = root / arm
        out.mkdir(parents=True, exist_ok=True)
        for split, items in [("train", rows), ("dev", dev), ("words", words), ("long", extra)]:
            data = encode(items)
            if split == "dev" or (split == "train" and arm == "one3"):
                assert data == (SOURCE / (split + ".jsonl")).read_bytes()
            (out / (split + ".jsonl.gz")).write_bytes(gzip.compress(data, mtime=0))
        if arm != "one3":
            check(arm + ".jsonl", [r for r in rows if r["subject"] == "logic"], write)
    check("words.jsonl", words, write)
    check("long.jsonl", extra, write)


def check(filename, rows, write):
    path = HERE / filename
    if write:
        path.write_bytes(encode(rows))
    if path.read_bytes() != encode(rows):
        raise ValueError("snapshot mismatch " + filename)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    prepare(args.out, args.write)
