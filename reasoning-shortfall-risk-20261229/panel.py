"""Build and score the bilingual finite-population shortage panel."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
def write(path, rows):
    content = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    path.write_bytes(gzip.compress(content.encode(), mtime=0))
    return {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file]


SETTINGS = (
    ("A library prepares kits for a class.", "Бібліотека готує набори для заняття."),
    ("A bakery prepares boxes for an order.", "Пекарня готує коробки для замовлення."),
    ("A community garden prepares seed trays for a workshop.", "Громадський сад готує лотки з насінням для майстерні."),
    ("A museum prepares booklets for a tour.", "Музей готує буклети для екскурсії."),
)
LABELS = {"en": ("Risk", "Mean shortage"), "uk": ("Ризик", "Середня нестача")}


def render(setting, language, supplies, weights, active, draft, reverse):
    cases = list(zip(supplies, weights))[::(-1 if reverse else 1)]
    if language == "en":
        report = ", ".join(f"{s} units on {w} cards" for s, w in cases)
        return (
            f"{SETTINGS[setting][0]} One planning card is drawn uniformly at random. "
            f"The cards list available stock: {report}. Each card lists exactly one stock amount. "
            f"The approved target is {active} units. The draft target is {draft} units. "
            "Use the approved target. What is the probability of a shortage? "
            "What is the expected number of missing units over all draws, counting zero when stock meets or exceeds the target? "
            "Give two lines with exact fractions: Risk: a/b\nMean shortage: c/d."
        )
    report = ", ".join(f"{s} одиниць на {w} картках" for s, w in cases)
    return (
        f"{SETTINGS[setting][1]} Навмання витягують одну картку, усі картки рівноймовірні. "
        f"На картках указано доступний запас: {report}. На кожній картці вказано один обсяг запасу. "
        f"Затверджена потреба становить {active} одиниць. У чернетці зазначено {draft} одиниць. "
        "Використайте затверджену потребу. Яка ймовірність нестачі? "
        "Яка очікувана кількість одиниць, яких бракує, за всіма витягуваннями? "
        "Якщо запас дорівнює потребі або перевищує її, вважайте нестачу нульовою. "
        "Запишіть точні дроби у двох рядках: Ризик: a/b\nСередня нестача: c/d."
    )


def formula(supplies, weights, threshold):
    below = [(s, w) for s, w in zip(supplies, weights) if s < threshold]
    total = sum(weights)
    shortage_weight = sum(w for _, w in below)
    available_weight = sum(s * w for s, w in below)
    return Fraction(shortage_weight, total), Fraction(threshold * shortage_weight - available_weight, total)


def visible_oracle(prompt, language):
    patterns = {
        "en": (r"(\d+) units on (\d+) cards", r"approved target is (\d+) units"),
        "uk": (r"(\d+) одиниць на (\d+) картках", r"Затверджена потреба становить (\d+) одиниць"),
    }
    cards, target = patterns[language]
    pairs = re.findall(cards, prompt)
    if len(pairs) != 4:
        raise ValueError("expected four visible stock groups")
    threshold = int(re.search(target, prompt)[1])
    outcomes = [max(threshold - int(s), 0) for s, count in pairs for _ in range(int(count))]
    return Fraction(sum(x != 0 for x in outcomes), len(outcomes)), Fraction(sum(outcomes), len(outcomes))


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, keys = [], []
    shortcuts = defaultdict(Counter)
    rng = random.Random(20261229)
    seen = set()
    for setting, kind in product(range(4), ("stable_risk", "exact_boundary", "crosses_two")):
        for repetition in range(6):
            while True:
                base = rng.randrange(10, 25)
                g, h, j = (rng.randrange(4, 9) for _ in range(3))
                stock = (base, base + g, base + g + h, base + g + h + j)
                weights = tuple(rng.randrange(2, 10) for _ in range(4))
                if (stock, weights) not in seen and len(set(weights)) > 1:
                    seen.add((stock, weights))
                    break
            if kind == "stable_risk":
                limits = (stock[1] + 1, stock[2] - 1)
            elif kind == "exact_boundary":
                limits = (stock[2], stock[2] + 1)
            else:
                limits = (stock[1], stock[2] + 1)
            world = f"shortfall-{len(rows) // 4 + 1:03}"
            # Balance whether the first visible stock row is the smallest or largest.
            reverse = repetition % 2 == 0
            for language, arm in product(LABELS, range(2)):
                active, draft = limits[arm], limits[1 - arm]
                prompt = render(setting, language, stock, weights, active, draft, reverse)
                gold = formula(stock, weights, active)
                if visible_oracle(prompt, language) != gold:
                    raise ValueError(f"independent oracle disagreement: {world}")
                ident = f"{world}-{language}-{arm}"
                rows.append({"id": ident, "prompt": prompt})
                keys.append(dict(id=ident, world=world, language=language, arm=arm,
                                 setting=setting, stratum=kind, gold=list(map(str, gold))))
                unweighted = formula(stock, (1,) * 4, active)
                mean_stock = Fraction(sum(s * w for s, w in zip(stock, weights)), sum(weights))
                inclusive_risk = Fraction(
                    sum(w for s, w in zip(stock, weights) if s <= active), sum(weights)
                )
                baseline = {
                    "count_meeting_target_as_shortage": (inclusive_risk, gold[1]),
                    "always_lower_target": formula(stock, weights, min(limits)),
                    "use_average_stock": (Fraction(active > mean_stock), max(active - mean_stock, 0)),
                    "ignore_card_weights": unweighted,
                    "conditional_severity": (gold[0], gold[1] / gold[0]),
                }
                for cell in ("all", f"{language}/{kind}", kind, f"setting-{setting}"):
                    counts = shortcuts[cell]
                    counts["rows"] += 1
                    for name, prediction in baseline.items():
                        counts[f"{name}_risk"] += prediction[0] == gold[0]
                        counts[f"{name}_mean_shortage"] += prediction[1] == gold[1]
                        counts[f"{name}_full"] += prediction == gold
    rng.shuffle(rows)
    files = {name: write(out / name, data) for name, data in (
        ("held-input.jsonl.gz", rows), ("held-key.jsonl.gz", keys)
    )}
    manifest = dict(license="CC0-1.0", provenance="Original synthetic text and finite card populations",
                    split="held", worlds=len(keys) // 4, files=files, shortcuts=shortcuts)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def parse_answer(answer, language):
    first, second = map(re.escape, LABELS[language])
    fraction = r"([0-9]{1,30}(?:/[0-9]{1,30})?)"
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
    strata = {}
    for ident, row in keys.items():
        lang = row["language"]
        given = parse_answer(supplied.get(ident, ""), lang)
        expected = tuple(map(Fraction, row["gold"]))
        counts = fields[lang]
        counts.update(rows=1, missing=ident not in supplied, risk=given[0] == expected[0],
                      mean_shortage=given[1] == expected[1], full=given == expected)
        pairs[row["world"], lang].append(given == expected)
        strata[row["world"]] = row["stratum"]
    bilingual = Counter()
    by_stratum = defaultdict(Counter)
    worlds = {world for world, _ in pairs}
    for world in worlds:
        uk = all(pairs[world, "uk"])
        en = all(pairs[world, "en"])
        outcome = "both" if uk and en else "uk_only" if uk else "en_only" if en else "neither"
        bilingual[outcome] += 1
        by_stratum[strata[world]][outcome] += 1
    return {"fields": fields, "worlds": len(worlds), "bilingual": bilingual, "by_stratum": by_stratum}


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
