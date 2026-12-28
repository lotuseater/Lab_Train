"""Build bilingual exact-probability and whole-percent controls."""

import argparse
from collections import Counter
from fractions import Fraction
import gzip
import hashlib
from itertools import permutations, product
import json
from pathlib import Path
import random
import re

LANGUAGES = ("en", "uk")
DOMAINS = {
    "library": {
        "en": ("A library samples returned books.", ("a soft cover", "a hard cover", "a spiral binding"),
               ("fiction", "nonfiction"), "needs repair"),
        "uk": ("Бібліотека вибірково перевіряє повернуті книжки.", ("м’яка обкладинка", "тверда обкладинка", "пружинна палітурка"),
               ("художня література", "нехудожня література"), "потребує ремонту"),
    },
    "garden": {
        "en": ("A community garden samples seedlings.", ("sun", "partial shade", "shade"),
               ("a small tray", "a large tray"), "has a new leaf"),
        "uk": ("У громадському саду вибірково оглядають сіянці.", ("сонце", "півтінь", "тінь"),
               ("малий лоток", "великий лоток"), "має новий листок"),
    },
    "studio": {
        "en": ("A pottery studio samples tiles.", ("blue glaze", "green glaze", "white glaze"),
               ("a smooth mold", "a textured mold"), "passes inspection"),
        "uk": ("У гончарній майстерні вибірково перевіряють плитку.", ("синя глазур", "зелена глазур", "біла глазур"),
               ("гладка форма", "фактурна форма"), "проходить перевірку"),
    },
}
INSTRUCTIONS = {
    "en": "Give the overall probability as a reduced fraction on line one and the nearest whole percentage on line two. Round an exact half upward.",
    "uk": "На першому рядку запишіть загальну ймовірність нескоротним дробом, на другому — цілим відсотком. Половину округліть угору.",
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def whole_percent(value):
    return int(value * 100 + Fraction(1, 2))


def probability(marginals, edges, denominator):
    pools = [tuple(Fraction(size, sum(weights)) for size in weights) for weights in marginals]
    weights = [a for a in pools[0]] if len(pools) == 1 else [a * b for a, b in product(*pools)]
    return sum((weight * Fraction(rate, denominator) for weight, rate in zip(weights, edges)), Fraction())


def finite_count(marginals, edges, denominator):
    """Enumerate tickets and favourable outcomes independently of the weighted sum."""
    bins = [[index for index, n in enumerate(pool) for _ in range(n)] for pool in marginals]
    total = success = 0
    for combination in product(*bins):
        index = combination[0] if len(bins) == 1 else combination[0] * 2 + combination[1]
        for roll in range(denominator):
            success += roll < edges[index]
            total += 1
    return Fraction(success, total)


def candidate(rng, family, axis):
    base = rng.choice((8, 12, 16, 20, 25))
    if family == "two_independent_factors":
        marginals = tuple((x, base - x) for x in rng.sample(range(2, base - 1), 2))
        other = rng.randrange(2)
        i, j = (other, other + 2) if axis == 0 else (2 * other, 2 * other + 1)
        cells = 4
    else:
        cells = 2 if family == "two_part_partition" else 3
        cuts = [0, *sorted(rng.sample(range(1, base), cells - 1)), base]
        marginals = (tuple(right - left for left, right in zip(cuts, cuts[1:])),)
        i, j = rng.sample(range(cells), 2)
    denominator = rng.choice((7, 8, 12, 16, 20, 25))
    left = rng.sample(range(1, denominator), cells)
    right = left.copy()
    right[i], right[j] = right[j], right[i]
    values = [probability(marginals, edges, denominator) for edges in (left, right)]
    if whole_percent(values[0]) == whole_percent(values[1]):
        return None
    for edges, value in zip((left, right), values):
        if value != finite_count(marginals, edges, denominator):
            raise ValueError("finite count disagrees")
    if len(marginals) == 2:
        flat = list(marginals)
        flat[axis] = (1, 1)
        relaxed = [probability(flat, edges, denominator) for edges in (left, right)]
        if relaxed[0] != relaxed[1]:
            raise ValueError("ignoring the changed factor should erase the contrast")
    return marginals, (left, right), denominator, values


def sampled(rng, family, axis):
    for _ in range(1000):
        item = candidate(rng, family, axis)
        if item is not None:
            return item
    raise ValueError("insufficient valid variants")


def fraction(n, d):
    return f"{n}/{d}"


def world_key(marginals, possibilities, denominator):
    """Canonicalize the two fact alternatives and arbitrary category names."""
    if len(marginals) == 1:
        pool = marginals[0]
        forms = []
        for order in permutations(range(len(pool))):
            probabilities = tuple(Fraction(pool[i], sum(pool)) for i in order)
            rates = tuple(sorted(tuple(Fraction(arm[i], denominator) for i in order) for arm in possibilities))
            forms.append((probabilities, rates))
        return ("partition", min(forms))

    forms = []
    for transpose, flip_a, flip_b in product((False, True), repeat=3):
        axes = (1, 0) if transpose else (0, 1)
        ra, rb = ((1, 0) if flip else (0, 1) for flip in (flip_a, flip_b))
        cells = tuple(2 * a + b if not transpose else 2 * b + a for a, b in product(ra, rb))
        a = Fraction(marginals[axes[0]][ra[0]], sum(marginals[axes[0]]))
        b = Fraction(marginals[axes[1]][rb[0]], sum(marginals[axes[1]]))
        rates = tuple(sorted(tuple(Fraction(arm[i], denominator) for i in cells) for arm in possibilities))
        forms.append((a, b, rates))
    return ("factorial", min(forms))


def render(domain, lang, marginals, rates, denom, layout):
    title, kinds, secondary, outcome = DOMAINS[domain][lang]
    ranked = len(marginals) == 2
    en = lang == "en"
    group_sizes = [", ".join(f"{label}: {fraction(count, sum(weights))}"
                             for label, count in zip(labels, weights))
                   for labels, weights in zip((kinds, secondary), marginals)]
    explanation = ("The two categories are independently distributed." if en
                   else "Дві ознаки в цій моделі незалежні.") if ranked else (
        "The listed categories are mutually exclusive and cover the whole sample." if en
        else "Наведені категорії взаємно виключні й охоплюють усю вибірку."
    )
    lines = [title, explanation, ("Category frequencies: " if en else "Частки категорій: ") + group_sizes[0] + "."]
    if ranked:
        lines.append(("Second category frequencies: " if en else "Частки другої категорії: ") + group_sizes[1] + ".")
    indexes = list(product(range(2), repeat=2)) if ranked else [(i,) for i in range(len(marginals[0]))]
    rows = []
    for indices, rate in zip(indexes, rates):
        labels = [pool[i] for i, pool in zip(indices, (kinds, secondary))]
        label = " / ".join(labels)
        rows.append(f"{label}: {fraction(rate, denom)}.")
    predicate = (f"Within each category, the following fraction {outcome}."
                 if en else f"Наведені частки показують, яка частина кожної категорії {outcome}.")
    if layout:
        body = "\n".join(f"- {row}" for row in reversed(rows))
        return "\n\n".join((" ".join(lines), predicate + "\n" + body, INSTRUCTIONS[lang]))
    return "\n".join((*lines, predicate, " ".join(rows), INSTRUCTIONS[lang]))


def word_bag(text):
    return Counter(re.findall(r"[^\W_]+", text.casefold()))


def answer(lang, value, marginals, rates, denom):
    pools = [[Fraction(n, sum(weights)) for n in weights] for weights in marginals]
    weights = pools[0] if len(pools) == 1 else [a * b for a, b in product(*pools)]
    calculation = " + ".join(f"{fraction(w.numerator, w.denominator)} × {fraction(r, denom)}"
                             for w, r in zip(weights, rates))
    prefix = "Weighted sum" if lang == "en" else "Зважена сума"
    result = fraction(value.numerator, value.denominator)
    return f"{result}\n{whole_percent(value)}%\n{prefix}: {calculation} = {result}."


def write(path, rows):
    raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
    with path.open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as archive:
            archive.write(raw)
    return {"rows": len(rows), "sha256_uncompressed": digest(raw), "sha256_gzip": digest(path.read_bytes())}


def build(out, seed, train, held):
    out.mkdir(parents=True, exist_ok=True)
    seen = set()
    world_keys = set()
    summary, files = {}, {}
    for split, count in (("train", train), ("held", held)):
        stats, prompts, keys = Counter(), [], []
        is_held = split == "held"
        families = (("two_independent_factors", 0), ("two_independent_factors", 1)) if is_held else (
            ("two_part_partition", None), ("three_part_partition", None)
        )
        for domain in DOMAINS:
            for family, axis in families:
                for ordinal in range(count):
                    group = f"percent28-{split}-{domain}-{family}-{axis}-{ordinal:04}"
                    rng = random.Random(int(digest(f"{seed}/{group}".encode()), 16))
                    for _ in range(1000):
                        marginals, possibilities, denominator, values = sampled(rng, family, axis)
                        key = world_key(marginals, possibilities, denominator)
                        if key not in world_keys:
                            world_keys.add(key)
                            break
                    else:
                        raise ValueError("unable to find another canonical world")
                    stats.update({"groups": 1, "distinct_canonical_groups": 1, "numerical_oracle_matches": 2})
                    stats["halfway_rounding_cases"] += sum((p * 100) % 1 == Fraction(1, 2) for p in values)
                    if is_held:
                        stats[f"pairs_erased_by_flattening_factor_{axis + 1}"] += 1
                    for language, layout in product(LANGUAGES, (False, True) if is_held else (False,)):
                        inputs = [render(domain, language, marginals, rates, denominator, layout)
                                  for rates in possibilities]
                        if inputs[0] == inputs[1] or word_bag(inputs[0]) != word_bag(inputs[1]):
                            raise ValueError("paired prompts must differ and have the same word bag")
                        for alternative, (prompt, rates, value) in enumerate(zip(inputs, possibilities, values)):
                            normalized = " ".join(prompt.casefold().split())
                            if normalized in seen:
                                raise ValueError("duplicate prompt")
                            seen.add(normalized)
                            variant = "layout" if layout else "base"
                            identifier = f"{group}-{language}-{variant}-{alternative}"
                            stats.update({"rows": 1, "equal_bag_pairs": int(alternative == 0)})
                            if is_held:
                                prompts.append({"id": identifier, "prompt": prompt})
                                keys.append({"id": identifier, "group_id": group, "language": language,
                                             "domain": domain, "family": family, "variant": variant, "arm": alternative,
                                             "axis": axis + 1, "fraction": fraction(value.numerator, value.denominator),
                                             "percent": whole_percent(value)})
                            else:
                                prompts.append({"id": identifier, "group_id": group, "language": language,
                                                "domain": domain, "prompt": prompt,
                                                "response": answer(language, value, marginals, rates, denominator)})
        if is_held:
            files["held-input.jsonl.gz"] = write(out / "held-input.jsonl.gz", prompts)
            files["held-key.jsonl.gz"] = write(out / "held-key.jsonl.gz", keys)
        else:
            files["train.jsonl.gz"] = write(out / "train.jsonl.gz", prompts)
        summary[split] = stats
    manifest = {
        "schema": "lab_train.probability_percent_control.v1",
        "licence": "CC0-1.0",
        "provenance": "Original author-controlled English/Ukrainian scenarios and deterministic finite sampling models.",
        "seed": seed, "groups_per_domain_and_family_or_axis": {"train": train, "held": held},
        "source_sha256": {"build.py": digest(Path(__file__).read_bytes())},
        "files": files, "counts": summary,
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=2026122803)
    parser.add_argument("--train", type=int, default=64)
    parser.add_argument("--held", type=int, default=24)
    args = parser.parse_args()
    if min(args.train, args.held) < 1:
        parser.error("group counts must be positive")
    build(args.out, args.seed, args.train, args.held)


if __name__ == "__main__":
    main()
