"""Develop equal-answer and changed-answer contrasts for two draws."""

import argparse
from collections import Counter
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEED = 83898424
WORLDS = 128
LEXICON = {
    "en": (
        "Ceramic tiles are sorted into four piles. The counts are {both} glazed squares, {g} glazed tiles of other shapes, {s} unglazed squares and {neither} other unglazed tiles.",
        "All tiles go into one bag. Draw twice, uniformly each time among the tiles then in the bag.",
        "Under procedure {code}, return the first tile to the bag.",
        "Under procedure {code}, set the first tile aside.",
        "Under procedure {code}, the first tile is {a}. What is the probability that the second tile is {b}? Give a fraction.",
    ),
    "uk": (
        "Керамічні плитки поділено на чотири купки. Квадратних із поливою є {both}, з поливою та іншою формою — {g}, квадратних без поливи — {s}, інших без поливи — {neither}.",
        "Усі плитки кладуть в один мішок. Роблять два випадкові витягування, щоразу рівноймовірно серед плиток, які на той момент у мішку.",
        "За процедурою {code} першу плитку повертають у мішок.",
        "За процедурою {code} першу плитку відкладають.",
        "У процедурі {code} перша плитка {a}. Яка ймовірність, що друга плитка буде {b}? Дайте відповідь дробом.",
    ),
}
FEATURE = {
    "en": (("glazed", "square"), ("glazed", "square")),
    "uk": (("з поливою", "квадратна"), ("з поливою", "квадратною")),
}
FIELDS = {k: r"[0-9]+" for k in ("both", "g", "s", "neither")}
FIELDS.update(code=r"T[KMPQ][0-9]{2}", a=r"[^.?!]+", b=r"[^.?!]+")


def fields(template, text):
    pattern = re.sub(
        r"\\\{(\w+)\\\}", lambda m: f"(?P<{m[1]}>{FIELDS[m[1]]})", re.escape(template)
    )
    result = re.fullmatch(pattern, text)
    return result.groupdict() if result else None


def enumerate_visible(prompt, lang):
    stock, introduction, *rules, question = prompt.splitlines()
    lex = LEXICON[lang]
    if introduction != lex[1] or len(rules) != 2:
        raise ValueError("wrong drawing setup")
    counts = fields(lex[0], stock)
    selected = fields(lex[4], question)
    first = FEATURE[lang][0].index(selected["a"])
    second = FEATURE[lang][1].index(selected["b"])
    procedures = {}
    for line in rules:
        replaces = fields(lex[2], line)
        code = replaces or fields(lex[3], line)
        procedures[code["code"]] = replaces is not None
    if len(procedures) != 2 or set(procedures.values()) != {False, True}:
        raise ValueError("wrong procedure list")
    replace = procedures[selected["code"]]
    flags = ((True, True), (True, False), (False, True), (False, False))
    tokens = [
        flag
        for name, flag in zip(("both", "g", "s", "neither"), flags, strict=True)
        for _ in range(int(counts[name]))
    ]
    eligible = [i for i, flag in enumerate(tokens) if flag[first]]
    success, total = 0, 0
    for i in eligible:
        for j, flag in enumerate(tokens):
            if replace or i != j:
                total += 1
                success += flag[second]
    return Fraction(success, total)


def rows():
    rng = random.Random(SEED)
    seen = set()
    for world in range(WORLDS):
        shift = 1 if world % 2 == 0 else -1
        while True:
            x, y = (rng.randint(10, 16) for _ in range(2))
            u, v = rng.randint(2, x - 2), rng.randint(2, y - 2)
            n, a, b, j = x * y, u * y, v * x, u * v
            if n > 120 and a != b and (n, a, b) not in seen:
                seen.add((n, a, b))
                break
        selected, decoy = [
            f"T{c}{rng.randrange(10, 99)}" for c in rng.sample("KMPQ", 2)
        ]
        reverse_slots = rng.randrange(2)
        wid = hashlib.sha256(f"dev-draw-invariant/{SEED}/{world}".encode()).hexdigest()
        for lang, changed, keep, direction in product(
            LEXICON, range(2), range(2), range(2)
        ):
            first, second = (b, a) if direction else (a, b)
            joint = j + shift * changed
            stable = Fraction(second, n)
            reduced = Fraction(first * second - joint, first * (n - 1))
            expected = reduced if keep else stable
            lex = LEXICON[lang]
            opts = (
                lex[2].format(code=decoy if keep else selected),
                lex[3].format(code=selected if keep else decoy),
            )
            if reverse_slots:
                opts = opts[::-1]
            prompt = "\n".join(
                (
                    lex[0].format(
                        both=joint, g=a - joint, s=b - joint, neither=n - a - b + joint
                    ),
                    lex[1],
                    *opts,
                    lex[4].format(
                        code=selected,
                        a=FEATURE[lang][0][direction],
                        b=FEATURE[lang][1][1 - direction],
                    ),
                )
            )
            if (reduced != stable) != bool(changed) or enumerate_visible(
                prompt, lang
            ) != expected:
                raise ValueError("association class or ticket enumeration disagrees")
            ident = hashlib.sha256(("draw-dev-row/" + prompt).encode()).hexdigest()
            yield {"id": ident, "prompt": prompt}, {
                "id": ident,
                "world_id": wid,
                "language": lang,
                "direction": direction,
                "condition": "changed" if changed else "invariant",
                "keep": keep,
                "answer": str(expected),
                "always_replace": str(stable),
                "forced_flip": str(
                    Fraction(first * second - j - shift, first * (n - 1))
                    if keep
                    else stable
                ),
            }


def build(out):
    records = sorted(rows(), key=lambda r: r[0]["id"])
    if len({p["id"] for p, _ in records}) != len(records):
        raise ValueError("reused prompts")
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for i, name in enumerate(("dev-input.jsonl.gz", "dev-key.jsonl.gz")):
        raw = "".join(
            json.dumps(pair[i], ensure_ascii=False, sort_keys=True) + "\n"
            for pair in records
        ).encode()
        payload = gzip.compress(raw, mtime=0)
        (out / name).write_bytes(payload)
        files[name] = {
            "rows": len(records),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    manifest = {
        "license": "CC0-1.0",
        "split": "development_only",
        "seed": SEED,
        "worlds": WORLDS,
        "source": "Original bilingual tile-selection examples",
        "census": Counter(k["condition"] for _, k in records),
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)
