"""Build and score paired integer counts under rounded-rate reporting."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
CONTEXTS = (
    ("A library tallies repaired books in a batch.", "Бібліотека підраховує відремонтовані книжки в партії."),
    ("A bakery tallies correctly labelled parcels.", "Пекарня підраховує правильно промарковані пакунки."),
    ("A gallery tallies photographs that have been catalogued.", "Галерея підраховує фотографії, внесені до каталогу."),
    ("A garden club tallies trays with seedlings.", "Садовий клуб підраховує лотки, у яких з’явилися сходи."),
)
STRATA = ("stable", "changed", "floor_only", "nearest_only", "exact_half")
LABELS = {"en": ("Counts", "Possibilities", "none"), "uk": ("Кількості", "Варіантів", "немає")}


def render(setting, lang, total, reported, active, reverse):
    if lang == "en":
        details = f"The total is {total}. The published rate in the counted category is {reported}%."
        rules = (
            "Drop the fractional part of the percentage.",
            "Round the percentage to the nearest integer, with exact halves rounded up.",
        )
        selector = f"Use rule {active}. Ignore rule {'B' if active == 'A' else 'A'}."
        ask = ("Find the smallest and largest compatible integer counts and how many counts are possible. "
               "If impossible, reply with Counts: none and Possibilities: 0, on separate lines. "
               "Otherwise use these two lines:\nCounts: min to max\nPossibilities: count")
    else:
        details = f"Загальна кількість: {total}. Опублікована частка в потрібній категорії: {reported}%."
        rules = (
            "Відкиньте дробову частину відсотка.",
            "Округліть відсоток до найближчого цілого, а рівно половину округлюйте вгору.",
        )
        selector = f"Застосуйте правило {active}. Правило {'B' if active == 'A' else 'A'} не застосовуйте."
        ask = ("Знайдіть найменшу й найбільшу можливу цілу кількість та вкажіть, скільки цілих значень підходить. "
               "Якщо розв’язків немає, запишіть Кількості: немає та Варіантів: 0 в окремих рядках. "
               "Інакше використайте такий формат:\nКількості: min до max\nВаріантів: число")
    if reverse:
        rules = rules[::-1]
    return "\n".join((CONTEXTS[setting][lang == "uk"], details,
                      f"A. {rules[0]}", f"B. {rules[1]}", selector, ask))


def bounds(total, reported, nearest):
    low = (2 * reported - nearest) * total
    high = (2 * reported + 2 - nearest) * total
    minimum = (low + 199) // 200
    maximum = (high - 1) // 200
    return [minimum, maximum, maximum - minimum + 1] if minimum <= maximum else [None, None, 0]


def enumerate_counts(total, reported, mode):
    passing = []
    for count in range(total + 1):
        whole, remainder = divmod(100 * count, total)
        if mode == "up":
            whole += 2 * remainder >= total
        elif mode == "even":
            whole += 2 * remainder > total or (2 * remainder == total and whole % 2 != 0)
        if whole == reported:
            passing.append(count)
    return [passing[0], passing[-1], len(passing)] if passing else [None, None, 0]


def oracle(prompt, lang):
    total, reported = map(int, re.findall(r"\d+", prompt)[:2])
    selector = r"^Use rule ([AB])\." if lang == "en" else r"^Застосуйте правило ([AB])\."
    selected = re.search(selector, prompt, flags=re.MULTILINE)[1]
    active = re.search(rf"^{selected}\. (.+)$", prompt, flags=re.MULTILINE)[1]
    nearest = active.startswith(("Round the percentage", "Округліть відсоток"))
    return enumerate_counts(total, reported, "up" if nearest else "floor")


def classify(total, reported, floor, nearest):
    if floor == nearest:
        return "stable" if floor[2] else None
    if not nearest[2]:
        return "floor_only"
    if not floor[2]:
        return "nearest_only"
    if reported % 2 and ((2 * reported - 1) * total) % 200 == 0:
        return "exact_half"
    return "changed"


def write(path, rows):
    blob = gzip.compress("".join(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n"
                                 for row in rows).encode(), mtime=0)
    path.write_bytes(blob)
    return dict(rows=len(rows), sha256=hashlib.sha256(blob).hexdigest())


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def build(out):
    rng = random.Random(9831)
    candidates = defaultdict(list)
    for total, p in product(range(34, 425), range(9, 90)):
        floor, nearest = bounds(total, p, False), bounds(total, p, True)
        kind = classify(total, p, floor, nearest)
        if kind:
            candidates[kind].append((total, p, floor, nearest))
    for bank in candidates.values():
        rng.shuffle(bank)
    rows, keys = [], []
    shortcuts = defaultdict(Counter)
    for mode, setting, repetition in product(STRATA, range(4), range(4)):
        total, reported, floor, near = candidates[mode].pop()
        world = f"rounding-{len(rows) // 4 + 1:03}"
        reverse = repetition % 2 != 0
        for lang, arm in product(LABELS, range(2)):
            nearest = (arm + repetition // 2) % 2 != 0
            active = "B" if nearest != reverse else "A"
            prompt = render(setting, lang, total, reported, active, reverse)
            gold = near if nearest else floor
            if oracle(prompt, lang) != gold:
                raise ValueError(f"visible oracle mismatch: {world}/{lang}/{arm}")
            ident = f"{world}-{lang}-{arm}"
            rows.append(dict(id=ident, prompt=prompt))
            keys.append(dict(id=ident, world=world, language=lang, stratum=mode,
                             rule="nearest" if nearest else "floor", gold=gold))
            stripped = reported * total
            point = (stripped + 50) // 100
            baselines = {
                "always_floor": floor,
                "always_nearest": near,
                "nearest_ties_even": enumerate_counts(total, reported, "even") if nearest else floor,
                "rounded_point_estimate": [point, point, 1],
            }
            for name in ("all", mode, f"{lang}/{mode}"):
                c = shortcuts[name]
                c.update(rows=1)
                for label, output in baselines.items():
                    c[label] += output == gold
    rng.shuffle(rows)
    out.mkdir(exist_ok=True, parents=True)
    files = {"held-input.jsonl.gz": write(out / "held-input.jsonl.gz", rows),
             "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", keys)}
    manifest = dict(license="CC0-1.0", split="held", worlds=len(keys) // 4, files=files,
                    provenance="Original Ukrainian and English reporting tasks", shortcuts=shortcuts)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


def answer_fields(answer, lang):
    first, second, empty = map(re.escape, LABELS[lang])
    joiner = "to" if lang == "en" else "до"
    match = re.fullmatch(rf"{first}: (?:([0-9]{{1,3}}) {joiner} ([0-9]{{1,3}})|{empty})\r?\n"
                         rf"{second}: ([0-9]{{1,3}})", answer.strip())
    if match is None:
        return None
    a, b, n = match.groups()
    return [int(a) if a is not None else None, int(b) if b is not None else None, int(n)]


def score(keys, predictions):
    index = {r["id"]: r for r in keys}
    answers = {}
    for row in predictions:
        ident, answer = row["id"], row["answer"]
        if ident not in index or ident in answers or not isinstance(answer, str):
            raise ValueError(f"invalid prediction: {ident}")
        answers[ident] = answer
    fields, pairs = defaultdict(Counter), defaultdict(list)
    world_strata = {}
    for ident, row in index.items():
        lang, world, mode = row["language"], row["world"], row["stratum"]
        actual = answer_fields(answers.get(ident, ""), lang)
        expected = row["gold"]
        for name in ("all", lang, mode):
            fields[name].update(rows=1, missing=ident not in answers,
                                bounds=actual is not None and actual[:2] == expected[:2],
                                possibilities=actual is not None and actual[2] == expected[2],
                                complete=actual == expected)
        pairs[world, lang].append(actual == expected)
        world_strata[world] = mode
    worlds = defaultdict(Counter)
    for world, mode in world_strata.items():
        uk, en = all(pairs[world, "uk"]), all(pairs[world, "en"])
        outcome = "both" if uk and en else "uk_only" if uk else "en_only" if en else "neither"
        for name in ("all", mode):
            worlds[name][outcome] += 1
    return dict(fields=fields, worlds=worlds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "data")
    scorer = sub.add_parser("score")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        print(json.dumps(score(read(args.key), read(args.predictions)), sort_keys=True, indent=2))
