"""Extend the Values formal bank with its existing pinned generators and wordings."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import shutil

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "reasoning-formal-20261222"
TRAIN_BANDS = {"counts": range(12, 17), "ahead": (9, 11), "logic": range(11, 18)}
HELD_BANDS = {"counts": range(17, 23), "ahead": (13, 15), "logic": range(18, 23)}
SEED = 10765


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_parent():
    spec = importlib.util.spec_from_file_location("formal_bank_1222", BASE / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_old(manifest):
    rows = {}
    for split, pins in manifest["files"].items():
        raw = gzip.decompress((BASE / "data" / pins["file"]).read_bytes())
        if digest(raw) != pins["sha256_uncompressed"]:
            raise ValueError(f"changed baseline {split}")
        rows[split] = list(map(json.loads, raw.splitlines()))
    return rows


def select_draw(parent, formal, lessons, wordings, subject, split, index, protected):
    if split == "train":
        low, high = lessons.SIZES[formal.LESSON[subject]][1]
        bounds = TRAIN_BANDS[subject]
    else:
        bounds = HELD_BANDS[subject]
        if subject == "logic":
            low, high = 11, 15
        else:
            size = bounds[index % len(bounds)]
            low = high = size - 2 if subject == "counts" else (size - 1) // 2
    # Formal chance draws accept ahead at these sizes. Logic has optional conjuncts,
    # so the drawn inference depth and the final statement count differ.
    rest = (index, low, high, split != "train", wordings)
    for attempt in range(2000):
        key = f"formal-longer {SEED} {split} {subject} {index} {attempt}"
        prompt, worked, wire, result, statements, question = formal.draw(subject, random.Random(key), *rest)
        if len(statements) not in bounds or prompt in protected:
            continue
        same, ends, q_end = parent.draw_spans(formal, lessons, subject, random.Random(key), *rest)
        if same != prompt or len(ends) != len(statements):
            raise ValueError("native source spans disagree with draw")
        if reason := formal.check(statements, question) or formal.grounded(statements, question, prompt):
            raise ValueError(reason)
        protected.add(prompt)
        ident = f"formal-longer/{split}/{subject}/{index:05d}"
        return dict(id=ident, world_id=ident, group_id=ident, split=split, seed=SEED,
                    index=100_000 + list(formal.SUBJECTS).index(subject) * 10_000 + index,
                    subject=subject, prompt=prompt, worked=worked, formal=wire, answer=result,
                    statements=statements, question=question,
                    statement_ends=[len(prompt[:end].encode()) for end in ends],
                    question_end=len(prompt[:q_end].encode()), writer="program:lab-formal-bank-1222",
                    wordings_writer=wordings.writer, licence="lab-generated")
    raise ValueError(f"no eligible draw {split}/{subject}/{index}")


def emit(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as fp:
        for row in rows:
            fp.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode())
    return dict(rows=len(rows), sha256=digest(path.read_bytes()))


def build(lab, out):
    baseline = json.loads((BASE / "MANIFEST.json").read_text())
    original = read_old(baseline)
    parent = load_parent()
    for name, pin in baseline["sources"].items():
        if digest((lab / parent.CODE / name).read_bytes()) != pin:
            raise ValueError(f"changed standard generator: {name}")
    formal, lessons = parent.load(lab)
    wordings = lessons.Wordings(lab / parent.CODE / "wordings.json")
    rng = random.Random(SEED)
    short = defaultdict(list)
    for r in original["train"]:
        short[r["subject"]].append(r)
    quotas = dict(counts=3333, ahead=3333, logic=3334)
    retained = [r for subject in formal.SUBJECTS for r in rng.sample(
        short[subject], len(short[subject]) - quotas[subject])]
    protected = {r["prompt"] for records in original.values() for r in records}
    additions = [select_draw(parent, formal, lessons, wordings, subject, "train", i, protected)
                 for subject in formal.SUBJECTS for i in range(quotas[subject])]
    quotas_held = Counter(r["subject"] for r in original["long"])
    held = [select_draw(parent, formal, lessons, wordings, subject, "longer", i, protected)
            for subject in formal.SUBJECTS for i in range(quotas_held[subject])]
    train = retained + additions
    rng.shuffle(train)
    rng.shuffle(held)
    out.mkdir(exist_ok=True, parents=True)
    files = {
        "train.jsonl.gz": emit(out / "train.jsonl.gz", train),
        "train-long.jsonl.gz": emit(out / "train-long.jsonl.gz", additions),
        "longer.jsonl.gz": emit(out / "longer.jsonl.gz", held),
        "longer-input.jsonl.gz": emit(out / "longer-input.jsonl.gz",
                                     [dict(id=r["id"], prompt=r["prompt"]) for r in held]),
    }
    for split, records in original.items():
        if split != "train":
            name = f"{split}.jsonl.gz"
            shutil.copyfile(BASE / "data" / name, out / name)
            files[name] = dict(rows=len(records), sha256=digest((out / name).read_bytes()))
    def census(rows):
        return Counter(f"{r['subject']}/{len(r['statements'])}" for r in rows)
    report = dict(source_manifest_sha256=digest((BASE / "MANIFEST.json").read_bytes()),
                  source_lab_commit=baseline["lab_commit"], source_files=baseline["sources"],
                  train_long_by_subject=quotas, train_long_lengths=census(additions), longer_lengths=census(held),
                  files=files)
    (out / "MANIFEST.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lab", type=Path, required=True)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    args = cli.parse_args()
    build(args.lab, args.out)
