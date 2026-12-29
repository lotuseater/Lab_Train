#!/usr/bin/env python3
"""Bank formal-v1-w72-names: w72's own train, byte for byte, with every held split
(dev, words, long, digits, held_all, other) told again with every person renamed to a
name no train row of any formal bank uses (GlueTrain 10799, review 10774). Nothing else
changes, so each row pairs with the same file's row of w72 by position and `index`.

The renaming is one global bijection from the person names of the train banks to fresh
names, drawn by a fixed seed. Character offsets (statement_ends, question_end) are moved
by the length change of each renamed name before them. Run from the Lab_Train root:
    python3 reasoning-formal-curve-20261225/w72-names/build.py
Every renamed row is checked: no old name left as a word, the reverse map gives the
source row back (offsets included), and every statement and question span reads the
source span with the names mapped.
"""
import gzip, hashlib, json, os, random, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(ROOT)
LAB_TRAIN = os.path.dirname(BASE)
TRAIN = [  # every train file whose person names must stay out of the split
    "reasoning-formal-20261222/data/train.jsonl.gz",
    "reasoning-formal-curve-20261225/w72/train.jsonl.gz",
    "reasoning-formal-curve-20261225/w72-longmix/data/train.jsonl.gz",
    "reasoning-formal-curve-20261225/w72-longmix/data/train-long.jsonl.gz",
]
W72 = "reasoning-formal-curve-20261225/w72/"
HELD = ["dev", "words", "long", "digits", "held_all", "other"]
SOURCES = {f"{s}.jsonl.gz": W72 + f"{s}.jsonl.gz" for s in HELD}   # renamed (w72-longmix dev is w72's dev)
COPIED = ["train.jsonl.gz", "shown.jsonl.gz", "WORDINGS.json"]       # byte for byte
FRESH = """Odile Kaveh Thandi Esko Ilse Radu Seren Imke Fenna Gaspar Hedda Ilan Jovan Kalina Lior
Malik Nuno Orla Paulo Rhea Sanne Teodor Ulla Vesna Wanda Xenia Yosef Zoran Agnes Bodil Cyril
Dagny Edvin Farid Gilda Halim Idris Jutta Kasimir Liesel Milos Nalani Otto Priya Rasmus Sabri
Tove Uriel Valko Wilma Zeno Annik Borek Chiara Dusan Emre Freya Goran Hilde Ismo Jaana Kenji
Lajos Meret Nils Oona Pia Sirpa Timo Ugo Vilja Bjorn Cosmin Dorota""".split()
SEED = 1229
PERSON_KEYS = ("who", "other")


def rows(path):
    with gzip.open(os.path.join(LAB_TRAIN, path), "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def person_names(rs):
    out = set()
    for r in rs:
        for _, args in r["statements"] + [r["question"]]:
            out.update(args[k] for k in PERSON_KEYS if k in args)
    return out


def all_words(paths):
    words = set()
    for p in paths:
        for r in rows(p):
            words.update(w.lower() for w in re.findall(r"[A-Za-z]+", r["prompt"]))
    return words


def bijection(old, words):
    fresh = [n for n in FRESH if n not in old and n.lower() not in words]
    if len(set(fresh)) != len(fresh) or len(fresh) < len(old):
        sys.exit(f"need {len(old)} fresh names, have {len(set(fresh))}")
    rng = random.Random(SEED)
    rng.shuffle(fresh)
    return dict(zip(sorted(old), fresh))


def rename_text(text, mapping, pattern):
    """Return renamed text and a function moving an old offset to the new one."""
    shifts = []  # (old end of a replaced name, cumulative length change)
    total = 0
    def sub(m):
        nonlocal total
        total += len(mapping[m.group(0)]) - len(m.group(0))
        shifts.append((m.end(), total))
        return mapping[m.group(0)]
    new = pattern.sub(sub, text)
    def move(offset):
        d = 0
        for end, cum in shifts:
            if end <= offset:
                d = cum
        return offset + d
    return new, move


def rename_row(r, mapping, pattern):
    out = json.loads(json.dumps(r))
    out["prompt"], move = rename_text(r["prompt"], mapping, pattern)
    out["statement_ends"] = [move(e) for e in r["statement_ends"]]
    out["question_end"] = move(r["question_end"])
    for key in ("formal", "worked", "answer"):
        if isinstance(r.get(key), str):
            out[key], _ = rename_text(r[key], mapping, pattern)
    for _, args in out["statements"] + [out["question"]]:
        for k in PERSON_KEYS:
            if k in args:
                args[k] = mapping[args[k]]
    out["renamed_people"] = {k: v for k, v in mapping.items() if k in person_names([r])}
    return out


def check(old_r, new_r, mapping, old_pattern):
    # every old name is gone, as a whole word, from every text field
    for key in ("prompt", "formal", "worked", "answer"):
        v = new_r.get(key)
        if isinstance(v, str) and old_pattern.search(v):
            raise AssertionError(f"{new_r['index']} {key}: old name left: {old_pattern.search(v).group(0)}")
    # reversing the map gives the original row back, offsets included
    back = {v: k for k, v in mapping.items()}
    rev = rename_row(new_r, back, re.compile(r"\b(" + "|".join(map(re.escape, sorted(back, key=len, reverse=True))) + r")\b"))
    for key in ("prompt", "formal", "worked", "answer", "statement_ends", "question_end", "statements", "question"):
        if rev.get(key) != old_r.get(key):
            raise AssertionError(f"{new_r['index']} {key}: reverse map does not give the original")
    # every statement span reads the same text with names mapped
    starts_old = [0] + old_r["statement_ends"]
    starts_new = [0] + new_r["statement_ends"]
    for i in range(len(old_r["statement_ends"])):
        a = old_r["prompt"][starts_old[i]:starts_old[i + 1]]
        b = new_r["prompt"][starts_new[i]:starts_new[i + 1]]
        if rename_text(a, mapping, old_pattern)[0] != b:
            raise AssertionError(f"{new_r['index']} statement {i}: span moved")
    q_old = old_r["prompt"][old_r["statement_ends"][-1]:old_r["question_end"]]
    q_new = new_r["prompt"][new_r["statement_ends"][-1]:new_r["question_end"]]
    if rename_text(q_old, mapping, old_pattern)[0] != q_new:
        raise AssertionError(f"{new_r['index']} question span moved")


def main():
    train_rows = [r for p in TRAIN for r in rows(p)]
    old = person_names(train_rows)
    words = all_words(TRAIN + list(SOURCES.values()))
    mapping = bijection(old, words)
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, sorted(old, key=len, reverse=True))) + r")\b")
    manifest = {"build": "w72-names/build.py", "seed": SEED, "train_files": TRAIN,
                "train_person_names": len(old), "mapping": mapping, "files": {}}
    for out_name, src in SOURCES.items():
        src_rows = rows(src)
        missing = person_names(src_rows) - old
        if missing:
            sys.exit(f"{src}: names outside train: {sorted(missing)}")
        new_rows = [rename_row(r, mapping, pattern) for r in src_rows]
        for a, b in zip(src_rows, new_rows):
            check(a, b, mapping, pattern)
        if person_names(new_rows) & old:
            sys.exit("a train name is left in a renamed row")
        body = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in new_rows).encode()
        path = os.path.join(ROOT, out_name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with gzip.GzipFile(path, "wb", mtime=0) as f:
            f.write(body)
        src_body = gzip.open(os.path.join(LAB_TRAIN, src), "rb").read()
        manifest["files"][out_name] = {
            "source": src, "source_sha256": hashlib.sha256(src_body).hexdigest(),
            "rows": len(new_rows), "sha256": hashlib.sha256(body).hexdigest(),
            "subjects": {s: sum(r["subject"] == s for r in new_rows) for s in sorted({r["subject"] for r in new_rows})},
            "rows_with_a_person": sum(bool(person_names([r])) for r in new_rows)}
    for name in COPIED:
        body = open(os.path.join(LAB_TRAIN, W72 + name), "rb").read()
        with open(os.path.join(ROOT, name), "wb") as f:
            f.write(body)
        manifest["files"][name] = {"source": W72 + name, "copied": True, "sha256": hashlib.sha256(body).hexdigest()}
    manifest["catalog_digests"] = ",".join(f"{n}={hashlib.sha256(open(os.path.join(ROOT, n + '.jsonl.gz'), 'rb').read()).hexdigest()}"
                                           for n in ["train"] + HELD)
    with open(os.path.join(ROOT, "MANIFEST.json"), "w") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({k: {kk: v[kk] for kk in ("rows", "rows_with_a_person")} for k, v in manifest["files"].items() if "rows" in v}))
    print(manifest["catalog_digests"])


if __name__ == "__main__":
    main()
