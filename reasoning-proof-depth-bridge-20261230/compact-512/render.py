"""Compact controlled-language alternate surface of the pinned #390 worlds."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from verify import FACT, QUESTION, parse

PINS = {
    "train.jsonl.gz": "457996a44c857b7081665e2959f67ffe437e2e015ac6dd07ed13a02b1b111ef3",
    "held-input.jsonl.gz": "85fc480eb766bbc2b2e9a1ec3ba4f1743b7aeda78bfd2e61b0ecc4fb9183f1e4",
    "held-key.jsonl.gz": "f2578e1ff51b26e1b1569238f712aaae17c99603b8f6b7c518fbe66b4d304253",
}
INTRO = {
    ("en", "train"): "All codes before a colon in a rule are required.",
    ("en", "held"): "All conditions before the colon are required for that person's conclusion.",
    ("uk", "train"): "У правилі потрібні всі коди перед двокрапкою.",
    ("uk", "held"): "Висновок діє для людини, яка має всі коди перед двокрапкою.",
}
SEPARATOR = {("en", "train"): "", ("en", "held"): "",
             ("uk", "train"): "", ("uk", "held"): ""}
QUESTION_FORMAT = {
    "en": "Does {owner} have {query}? Reply true, false, or unknown.",
    "uk": "Чи має {owner} код {query}? Відповідь: true, false або unknown.",
}


def surface(prompt, lang, split):
    rules = parse(prompt, lang, split)[1]
    lines = prompt.splitlines()
    facts = {}
    for line in lines[1:-1]:
        match = re.fullmatch(FACT[lang], line)
        if match:
            owner, trait = match.groups()
            facts.setdefault(owner, []).append(trait)
    owner, query = re.fullmatch(QUESTION[lang], lines[-1]).groups()
    if lang == "uk":
        owner, query = query, owner
    connective = " and " if lang == "en" else " і "
    negation = "not " if lang == "en" else "не "
    return "\n".join([
        INTRO[lang, split],
        "Register:" if lang == "en" else "Записи:",
        *(f"{p}: {', '.join(values)}." for p, values in sorted(facts.items())),
        "Rules:" if lang == "en" else "Правила:",
        *(f"{SEPARATOR[lang, split]}{connective.join(ant)}: {negation if neg else ''}{head}."
          for ant, head, neg in rules),
        QUESTION_FORMAT[lang].format(owner=owner, query=query),
    ])


def inputs(path):
    files = {}
    for name, sha in PINS.items():
        raw = (path / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError(f"source digest mismatch: {name}")
        files[name] = list(map(json.loads, gzip.decompress(raw).splitlines()))
    return files


def records(source):
    files = inputs(source)
    train = [dict(row, prompt=surface(row["prompt"], row["language"], "train"))
             for row in files["train.jsonl.gz"]]
    keys = {row["id"]: row for row in files["held-key.jsonl.gz"]}
    held = [dict(row, prompt=surface(row["prompt"], keys[row["id"]]["language"], "held"))
            for row in files["held-input.jsonl.gz"]]
    return {"train.jsonl.gz": train, "held-input.jsonl.gz": held,
            "held-key.jsonl.gz": files["held-key.jsonl.gz"]}


def write(source, out):
    out.mkdir(parents=True, exist_ok=True)
    pins = {}
    for name, rows in records(source).items():
        raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
        stream = io.BytesIO()
        with gzip.GzipFile(fileobj=stream, mode="wb", mtime=0) as archive:
            archive.write(raw.encode())
        payload = stream.getvalue()
        (out / name).write_bytes(payload)
        pins[name] = {"sha256": hashlib.sha256(payload).hexdigest(), "rows": len(rows)}
    result = {"license": "CC0-1.0", "new_worlds": 0, "source_pr": 390,
              "source_sha256": PINS, "files": pins}
    (out / "MANIFEST.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    args = p.parse_args()
    write(args.source, args.out)
