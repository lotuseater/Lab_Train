#!/usr/bin/env python3
"""Checks of the names bank, run from the Lab_Train root:
    python3 reasoning-formal-curve-20261225/w72-names/test_names.py
The files match MANIFEST.json; no held row names a person of any train bank; every row
pairs with w72's row (same answer, formal up to the names, same statement count); and the
row check has teeth: a copy whose offsets are not moved, or that keeps one old name, fails."""
import gzip, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B


def main():
    man = json.load(open(os.path.join(B.ROOT, "MANIFEST.json")))
    for name, f in man["files"].items():
        body = open(os.path.join(B.ROOT, name), "rb").read()
        if name.endswith(".gz"):
            body = gzip.decompress(body) if "copied" not in f else body
        assert hashlib.sha256(body).hexdigest() == f["sha256"], name
    mapping = man["mapping"]
    old = set(mapping)
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, sorted(old, key=len, reverse=True))) + r")\b")
    assert old == B.person_names([r for p in B.TRAIN for r in B.rows(p)]), "train names moved"
    for split in B.HELD:
        src = B.rows(B.W72 + f"{split}.jsonl.gz")
        new = B.rows("reasoning-formal-curve-20261225/w72-names/" + f"{split}.jsonl.gz")
        assert len(src) == len(new)
        assert not (B.person_names(new) & old), split
        for a, b in zip(src, new):
            assert (a["index"], a["answer"], a["subject"], len(a["statements"])) == (b["index"], b["answer"], b["subject"], len(b["statements"]))
            B.check(a, b, mapping, pattern)
    # teeth
    a = next(r for r in B.rows(B.W72 + "dev.jsonl.gz") if any(mapping[n] and len(mapping[n]) != len(n) for n in B.person_names([r])))
    good = B.rename_row(a, mapping, pattern)
    stale = dict(good, statement_ends=a["statement_ends"], question_end=a["question_end"])
    kept = dict(good, prompt=good["prompt"].replace(mapping[sorted(B.person_names([a]))[0]], sorted(B.person_names([a]))[0], 1))
    for bad in (stale, kept):
        try:
            B.check(a, bad, mapping, pattern)
        except AssertionError:
            continue
        raise SystemExit("the row check missed a broken row")
    print("ok: files, names, pairing and the check's teeth")


if __name__ == "__main__":
    main()
