"""Make worked sequential-draw training examples from a separate library domain."""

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
SEED = 83658376
WORLDS = 144
TEXT = {
    "en": (
        "A library trolley holds {both} illustrated hardcovers, {a} illustrated books with soft covers, {b} hardcovers with no illustrations, and {neither} books with neither feature.",
        "The library report lists {neither} books with neither feature and {b} unillustrated hardcovers. It also lists {a} illustrated softcovers and {both} illustrated hardcovers, all on the same trolley.",
        "The librarian picks uniformly from the trolley both times. The first book is put back before the second choice.",
        "The librarian picks uniformly from the trolley both times. The first book is set aside before the second choice.",
        "The first selection was {obs}. What is the probability that the second is {ask}? Give a reduced fraction and show the count of ordered pairs.",
    ),
    "uk": (
        "На бібліотечному візку кількість ілюстрованих книжок у твердій палітурці становить {both}, ілюстрованих у м’якій — {a}, неілюстрованих у твердій — {b}, а книжок без жодної ознаки — {neither}.",
        "За звітом про візок, книжок без жодної з двох ознак там {neither}, неілюстрованих у твердій палітурці — {b}. Ілюстрованих у м’якій палітурці є {a}, а ілюстрованих у твердій — {both}.",
        "Бібліотекар двічі вибирає з візка рівноймовірно серед доступних книжок. Першу книжку повертає перед другим вибором.",
        "Бібліотекар двічі вибирає з візка рівноймовірно серед доступних книжок. Першу книжку відкладає перед другим вибором.",
        "Перша вибрана книжка була {obs}. Яка ймовірність, що друга буде {ask}? Подайте нескоротний дріб і покажіть підрахунок упорядкованих пар.",
    ),
}
FEATURES = {
    "en": ("illustrated", "a hardcover"),
    "uk": ("ілюстрованою", "у твердій палітурці"),
}
MARKS = ((0, 1), (0,), (1,), ())
FIELDS = {
    "both": r"\d+",
    "a": r"\d+",
    "b": r"\d+",
    "neither": r"\d+",
    "obs": r"[^.?!]+",
    "ask": r"[^.?!]+",
}


def match(template, line):
    pattern = re.sub(
        r"\\\{(\w+)\\\}", lambda m: f"(?P<{m[1]}>{FIELDS[m[1]]})", re.escape(template)
    )
    hit = re.fullmatch(pattern, line)
    return hit.groupdict() if hit else None


def enumerate_prompt(prompt, lang):
    stock, rule, question = prompt.splitlines()
    t = TEXT[lang]
    counts = match(t[0], stock) or match(t[1], stock)
    query = match(t[4], question)
    first, second = (FEATURES[lang].index(query[k]) for k in ("obs", "ask"))
    keep = (t[2], t[3]).index(rule)
    books = [
        flags
        for key, flags in zip(("both", "a", "b", "neither"), MARKS, strict=True)
        for _ in range(int(counts[key]))
    ]
    n = successes = 0
    for i, a in enumerate(books):
        if first not in a:
            continue
        for j, b in enumerate(books):
            if keep and i == j:
                continue
            n += 1
            successes += second in b
    return successes, n


def examples():
    rng = random.Random(SEED)
    seen = set()
    for world in range(WORLDS):
        while True:
            both, a, b, neither = (rng.randint(16, 30) for _ in range(4))
            counts = (both, a, b, neither)
            n = sum(counts)
            if counts not in seen and a != b and n * both != (a + both) * (b + both):
                seen.add(counts)
                break
        group = f"library-second-draw-{SEED}-{world:03}"
        direction, style = world % 2, (world // 2) % 2
        margin_first, margin_second = (
            (both + a, both + b) if direction == 0 else (both + b, both + a)
        )
        for lang, keep in product(TEXT, range(2)):
            text = TEXT[lang]
            prompt = "\n".join(
                (
                    text[style].format(both=both, a=a, b=b, neither=neither),
                    text[2 + keep],
                    text[4].format(
                        obs=FEATURES[lang][direction], ask=FEATURES[lang][1 - direction]
                    ),
                )
            )
            denominator = margin_first * (n - keep)
            numerator = margin_first * margin_second - keep * both
            if enumerate_prompt(prompt, lang) != (numerator, denominator):
                raise ValueError("visible enumeration disagrees with pair count")
            if lang == "en":
                opening = f"There are {margin_first} choices for the observed first book and {n-keep} second choices for each."
                close = (
                    f"The two features overlap on {both} books, so remove {both} pairs that repeat the first book."
                    if keep
                    else "Returning the first book allows every combination of first and second choices."
                )
                result = f"That leaves {numerator} favorable ordered pairs out of {denominator}."
            else:
                opening = f"Книжок, що задовольняють умову першого вибору, є {margin_first}. Кількість можливих других виборів після кожного першого дорівнює {n-keep}."
                close = (
                    f"Кількість книжок з обома ознаками дорівнює {both}. Вилучаємо стільки ж пар, у яких та сама книжка повторюється."
                    if keep
                    else "Після повернення першої книжки можливі всі комбінації першого й другого виборів."
                )
                result = f"Кількість сприятливих упорядкованих пар дорівнює {numerator}, а всіх допустимих — {denominator}."
            answer = Fraction(numerator, denominator)
            response = (
                f"{answer.numerator}/{answer.denominator}\n{opening} {close} {result}"
            )
            ident = hashlib.sha256(
                ("worked-library-draw:" + prompt).encode()
            ).hexdigest()
            yield {
                "id": ident,
                "group_id": group,
                "language": lang,
                "topic": "probability",
                "source_family": "library-second-draw",
                "prompt": prompt,
                "response": response,
            }


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    records = sorted(examples(), key=lambda r: r["id"])
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("duplicate training prompts")
    raw = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in records
    ).encode()
    payload = gzip.compress(raw, mtime=0)
    name = "train.jsonl.gz"
    (out / name).write_bytes(payload)
    manifest = {
        "source": "Original bilingual worked library sampling",
        "split": "optional_train_only",
        "license": "CC0-1.0",
        "seed": SEED,
        "worlds": WORLDS,
        "language": Counter(row["language"] for row in records),
        "files": {
            name: {"rows": len(records), "sha256": hashlib.sha256(payload).hexdigest()}
        },
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    build(cli.parse_args().out)
