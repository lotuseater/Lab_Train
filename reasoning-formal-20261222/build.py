"""Build the formal-answer reasoning bank (22 Dec 2026) from the Lab's own generators.

Every row is one lessons.py question (logic, looking ahead with chances, counting stories) drawn by the Lab's
glue-net code/formal.py with each sentence's slot recorded, so a row carries, besides the prompt and its worked
answer, the exact formal statements of its problem: the targets an input glue (formaliser) can be trained on, and
the text a formal-answer arm writes for the exact engine. No text is parsed, and no prose is written here: the
sentences come from lessons.Wordings (writer recorded in the manifest), the formal text from formal.serialize.

Splits follow formal.bank: dev (taught sizes and wordings), words (held wordings), long (lessons' long sizes), each
the same for every seed; shown (seed 0's first lessons); train (the seed's own). Rows are deduplicated by prompt text,
as formal.bank deduplicates by prompt tokens, so a run's tokenized bank and these rows hold the same questions unless
two prompts differ only in a way the tokenizer erases (none were seen).

    python build.py --lab /path/to/probabilistic-learning-lab --out data [--train 20000 --tests 256 --seed 0]
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import itertools
import json
import random
import subprocess
import sys
from pathlib import Path

CODE = "tools/lab-jobs/kinds/glue-net/code"
PINNED = ("formal.py", "lessons.py", "wordings.json")
WRITER = "program:lab-formal-bank-1222"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(lab: Path):
    sys.path.insert(0, str(lab / CODE))
    import formal  # noqa: E402
    import lessons  # noqa: E402
    return formal, lessons


def draw_spans(formal, lessons, subject, rng, number, low, high, held, wordings):
    """formal.draw's steps (same rng calls), keeping the recorded sentence texts, so each statement's end in the prompt
    is known: (prompt, character end of each statement's sentence, end of the question), offsets end-exclusive. These
    are the places a working memory writes a statement node, for stage B of the organic plan. A wording may hold a full
    stop inside its sentence, so the ends come from the recorded sentences, not from punctuation."""
    for _ in range(1000):
        rec = formal._Recording(wordings)
        turn = number * len(lessons.STORIES) + tuple(lessons.STORIES).index("counts") if subject == "counts" else number
        kind, prompt, _, _, _ = lessons.question(formal.LESSON[subject], rng, turn, low, high, held, rec)
        if kind != subject:
            continue
        said, ask, _ = prompt.split("\n")
        ends, at = [], 0
        for text in formal._sentences(said, rec.said):
            at += len(text)
            ends.append(at)
            at += 1
        return prompt, ends, len(said) + 1 + len(ask)
    raise ValueError(f"{subject}: no question of that kind in 1000 draws")


def rows_of(formal, lessons, wordings, split, rng_name, i, size, held, seed):
    subject = formal.SUBJECTS[i % len(formal.SUBJECTS)]
    sizes = lessons.SIZES[formal.LESSON[subject]]
    rest = (i // len(formal.SUBJECTS), *sizes[size], held, wordings)
    prompt, worked, text, result, statements, question = formal.draw(subject, random.Random(rng_name), *rest)
    same, ends, question_end = draw_spans(formal, lessons, subject, random.Random(rng_name), *rest)
    if same != prompt or len(ends) != len(statements):
        raise ValueError(f"{split} {i}: the span draw differs from formal.draw")
    return {"split": split, "seed": seed, "index": i, "subject": subject, "prompt": prompt, "worked": worked,
            "formal": text, "answer": result,
            "statements": [[slot, fields] for slot, fields in statements], "question": list(question),
            "statement_ends": ends, "question_end": question_end,
            "writer": WRITER, "wordings_writer": wordings.writer, "licence": "lab-generated"}


def build(lab: Path, train: int, tests: int, seed: int):
    formal, lessons = load(lab)
    wordings = lessons.Wordings()
    out, seen = {}, set()
    for split, size, held in (("dev", 0, False), ("words", 0, True), ("long", 1, False)):
        got = [rows_of(formal, lessons, wordings, split, f"formal {split} {i}", i, size, held, seed) for i in range(tests)]
        out[split] = got
        seen.update(r["prompt"] for r in got)

    def lessons_of(s, count, seen, split):
        made = []
        for i in itertools.count():
            if len(made) == count:
                return made
            if i > 4 * count + 1000:
                raise ValueError(f"only {len(made)} different lessons in {i} draws, not {count}")
            r = rows_of(formal, lessons, wordings, split, f"formal train {s} {i}", i, 0, False, s)
            if r["prompt"] not in seen:
                seen.add(r["prompt"])
                made.append(r)
    out["shown"] = lessons_of(0, lessons.SHOWN, set(seen), "shown")
    if seed != 0:
        seen.update(r["prompt"] for r in out["shown"])
    out["train"] = lessons_of(seed, train, seen, "train")
    for split, rows in out.items():
        for r in rows:
            why = formal.check([tuple(s) for s in r["statements"]], tuple(r["question"])) or \
                formal.grounded([tuple(s) for s in r["statements"]], tuple(r["question"]), r["prompt"])
            if why:
                raise ValueError(f"{split} {r['index']}: refused: {why}")
            if formal.serialize([tuple(s) for s in r["statements"]], tuple(r["question"])) not in r["formal"]:
                raise ValueError(f"{split} {r['index']}: formal text and statements differ")
    return out, wordings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("data"))
    ap.add_argument("--train", type=int, default=20000)
    ap.add_argument("--tests", type=int, default=256)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    out, wordings = build(a.lab, a.train, a.tests, a.seed)
    a.out.mkdir(parents=True, exist_ok=True)
    files = {}
    for split, rows in out.items():
        raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()
        path = a.out / f"{split}.jsonl.gz"
        with gzip.GzipFile(path, "wb", mtime=0) as f:
            f.write(raw)
        files[split] = {"file": path.name, "rows": len(rows), "sha256_uncompressed": hashlib.sha256(raw).hexdigest(),
                        "by_subject": {s: sum(r["subject"] == s for r in rows) for s in ("logic", "ahead", "counts")}}
    code = a.lab / CODE
    try:
        commit = subprocess.run(["git", "-C", str(a.lab), "rev-parse", "HEAD"], capture_output=True, text=True,
                                check=True).stdout.strip()
    except Exception:
        commit = "unknown"
    manifest = {"bank": "reasoning-formal-20261222", "lab_commit": commit,
                "sources": {name: sha256(code / name) for name in PINNED},
                "wordings_sha256": wordings.sha256, "wordings_writer": wordings.writer, "writer": WRITER,
                "settings": {"train": a.train, "tests": a.tests, "seed": a.seed}, "files": files}
    (a.out.parent / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({k: v["rows"] for k, v in files.items()}))


if __name__ == "__main__":
    main()
