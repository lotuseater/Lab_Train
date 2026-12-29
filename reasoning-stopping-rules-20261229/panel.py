"""Build and score the bilingual finite-population stopping panel."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from math import perm
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SETTINGS = (
    ("A library draws returned books from a cart.", "У бібліотеці з візка вибирають повернені книжки."),
    ("A bakery draws order slips from a box.", "У пекарні з коробки витягують бланки замовлень."),
    ("A museum draws tickets from a bag.", "У музеї з мішка витягують квитки."),
    ("A community garden draws seed packets from a basket.", "У громадському саду з кошика вибирають пакети насіння."),
)
LABELS = {"en": ("Exact draw", "Given a match"), "uk": ("Точний номер", "За умови збігу")}


def render(setting, language, m, n, limit, target, active):
    other = "N" if active == "M" else "M"
    if language == "en":
        return (
            f"{SETTINGS[setting][0]} There are {m} items marked M and {n} marked N. "
            "Draw uniformly at random one at a time without putting items back. "
            f"Use marker {active}. Ignore marker {other}. "
            f"Stop at the first item with the selected marker or after draw {limit}, whichever comes first. "
            f"What is the probability that the first match is on draw {target}? "
            f"What is that probability given that a match occurred by draw {limit}? "
            "Give two lines with exact fractions: Exact draw: a/b\nGiven a match: c/d."
        )
    return (
        f"{SETTINGS[setting][1]} Позначку M мають {m} предметів, позначку N — {n}. "
        "Вибирають навмання по одному предмету. Кожен із тих, що залишилися, має однаковий шанс. Вибрані предмети не повертають. "
        f"Шукають позначку {active}. Позначку {other} ігнорують. "
        f"Вибір припиняють за першого збігу з шуканою позначкою або після вибору №{limit}, залежно від того, що станеться раніше. "
        f"Яка ймовірність, що перший збіг станеться під час вибору №{target}? "
        f"А яка ця ймовірність за умови, що збіг стався не пізніше вибору №{limit}? "
        "Запишіть точні дроби у двох рядках: Точний номер: a/b\nЗа умови збігу: c/d."
    )


def formula(matches, misses, limit, target):
    total = matches + misses
    exact = Fraction(perm(misses, target - 1) * matches, perm(total, target))
    by_limit = 1 - Fraction(perm(misses, limit), perm(total, limit))
    return exact, exact / by_limit


def visible_oracle(prompt, language):
    m, n, limit, target, repeated_limit = map(int, re.findall(r"[0-9]+", prompt))
    if limit != repeated_limit:
        raise ValueError("inconsistent draw limit")
    selector = {"en": r"Use marker ([MN])\.", "uk": r"Шукають позначку ([MN])\."}
    active = re.search(selector[language], prompt)[1]
    exact = matched = total = 0
    for prefix in product("MN", repeat=limit):
        possible = m, n
        ways = 1
        for marker in prefix:
            left, right = possible
            if marker == "M":
                ways *= left
                possible = left - 1, right
            else:
                ways *= right
                possible = left, right - 1
        total += ways
        if active in prefix:
            matched += ways
            if prefix.index(active) + 1 == target:
                exact += ways
    return Fraction(exact, total), Fraction(exact, matched)


def with_replacement(matches, misses, limit, target):
    p = Fraction(matches, matches + misses)
    exact = (1 - p) ** (target - 1) * p
    return exact, exact / (1 - (1 - p) ** limit)


def write(path, rows):
    content = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    path.write_bytes(gzip.compress(content.encode(), mtime=0))
    return {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, keys = [], []
    shortcuts = defaultdict(Counter)
    rng = random.Random(20261229)
    used = set()
    for setting, limit, target in product(range(4), (3, 4, 5), (1, 2, 3)):
        pairs = list(product(range(6, 15), repeat=2))
        rng.shuffle(pairs)
        chosen = 0
        for m, n in pairs:
            identity = min(m, n), max(m, n), limit, target
            left = formula(m, n, limit, target)
            right = formula(n, m, limit, target)
            if identity in used or left[1] == right[1] or (left[0] == right[0]) != (target == 2):
                continue
            used.add(identity)
            world = f"stopping-{len(rows) // 4 + 1:03}"
            for language, active in product(LABELS, "MN"):
                matches, misses = (m, n) if active == "M" else (n, m)
                prompt = render(setting, language, m, n, limit, target, active)
                gold = left if active == "M" else right
                if visible_oracle(prompt, language) != gold:
                    raise ValueError(f"independent oracle disagreement: {world}")
                ident = f"{world}-{language}-{active.lower()}"
                rows.append({"id": ident, "prompt": prompt})
                keys.append(dict(id=ident, world=world, language=language, marker=active, setting=setting,
                                 limit=limit, target=target, gold=list(map(str, gold))))
                baseline = {
                    "ignore_selected_marker": left,
                    "ignore_condition": (gold[0], gold[0]),
                    "sample_with_replacement": with_replacement(matches, misses, limit, target),
                }
                for cell in ("all", f"{language}/{limit}/{target}", f"setting-{setting}"):
                    counts = shortcuts[cell]
                    counts["rows"] += 1
                    for name, prediction in baseline.items():
                        counts[f"{name}_exact_draw"] += prediction[0] == gold[0]
                        counts[f"{name}_given_match"] += prediction[1] == gold[1]
                        counts[f"{name}_full"] += prediction == gold
            chosen += 1
            if chosen == 3:
                break
        if chosen != 3:
            raise ValueError("insufficient worlds for cell")
    rng.shuffle(rows)
    files = {name: write(out / name, data) for name, data in (
        ("held-input.jsonl.gz", rows), ("held-key.jsonl.gz", keys)
    )}
    manifest = dict(license="CC0-1.0", provenance="Original synthetic text and enumerated finite populations",
                    split="held", worlds=len(keys) // 4, files=files, shortcuts=shortcuts)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def parse_answer(answer, language):
    first, second = map(re.escape, LABELS[language])
    fraction = r"([0-9]{1,30}/[0-9]{1,30})"
    match = re.fullmatch(first + ": " + fraction + r"\r?\n" + second + ": " + fraction, answer.strip())
    if match:
        try:
            return tuple(map(Fraction, match.groups()))
        except ZeroDivisionError:
            pass
    return (None, None)


def score(key, predictions):
    keys = {row["id"]: row for row in key}
    supplied = {}
    for row in predictions:
        ident, answer = row["id"], row["answer"]
        if ident not in keys or ident in supplied or not isinstance(answer, str):
            raise ValueError(f"invalid or duplicate prediction: {ident}")
        supplied[ident] = answer
    fields = defaultdict(Counter)
    pairs = defaultdict(list)
    for ident, row in keys.items():
        lang = row["language"]
        given = parse_answer(supplied.get(ident, ""), lang)
        expected = tuple(map(Fraction, row["gold"]))
        counts = fields[lang]
        counts.update(rows=1, missing=ident not in supplied, exact_draw=given[0] == expected[0],
                      given_match=given[1] == expected[1], full=given == expected)
        pairs[row["world"], lang].append(given == expected)
    bilingual = Counter()
    worlds = {world for world, _ in pairs}
    for world in worlds:
        uk = all(pairs[world, "uk"])
        en = all(pairs[world, "en"])
        bilingual["both" if uk and en else "uk_only" if uk else "en_only" if en else "neither"] += 1
    return {"fields": fields, "worlds": len(worlds), "bilingual": bilingual}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    builder = commands.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "data")
    scorer = commands.add_parser("score")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        print(json.dumps(score(read(args.key), read(args.predictions)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
