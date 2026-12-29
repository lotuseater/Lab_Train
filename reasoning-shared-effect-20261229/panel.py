"""Bilingual held posterior controls for two independent causes of a shared effect."""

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
UNITS = 20
SETTINGS = (
    ("A records a delay in typesetting, B a delay in printing, and E a late magazine.",
     "A означає затримку верстки, B — затримку друку, а E — запізнення журналу."),
    ("A marks a cold night, B a dry morning, and E wilted seedlings.",
     "A означає холодну ніч, B — сухий ранок, а E — зів’ялу розсаду."),
    ("A marks a late delivery, B a late setup, and E a late start at a book fair.",
     "A означає запізнілу доставку, B — затримку підготовки, а E — пізній початок книжкового ярмарку."),
)
LABELS = {"en": ("higher", "lower", "same"), "uk": ("вища", "нижча", "та сама")}


def direction(left, right):
    return 0 if right > left else 1 if right < left else 2


def posterior(base_b, rates, effect):
    likelihoods = rates if effect else tuple(UNITS - r for r in rates)
    results = []
    for off, on in (likelihoods[:2], likelihoods[2:]):
        mass = base_b * on
        results.append(Fraction(mass, mass + (UNITS - base_b) * off))
    return tuple(results)


def prompt(language, setting, base_a, base_b, rates, effect):
    preface = SETTINGS[setting][language == "uk"]
    counts = [f"A={a}, B={b}: {n}/20" for (a, b), n in zip(product((0, 1), repeat=2), rates, strict=True)]
    if language == "en":
        return "\n".join((
            preface,
            "A and B are independent before observing E. Each variable is 1 when present and 0 when absent.",
            f"P(A=1) = {base_a}/20, P(B=1) = {base_b}/20.",
            "The table gives P(E=1) for each joint state of A and B.",
            *counts, f"Observed: E={effect}.",
            "Find the probability of B=1 with that observation, first if A=0 and then if A=1.",
            "Write the two reduced fractions on separate lines, then higher, lower, or same for the second probability relative to the first.",
        ))
    return "\n".join((
        preface,
        "До спостереження E події A і B незалежні. Значення 1 означає наявність, а 0 — відсутність події.",
        f"P(A=1) = {base_a}/20, P(B=1) = {base_b}/20.",
        "Таблиця задає P(E=1) для кожної пари значень A і B.",
        *counts, f"Спостереження: E={effect}.",
        "Знайдіть імовірність B=1 за цього спостереження спочатку за умови A=0, а потім за умови A=1.",
        "Запишіть два нескоротні дроби на окремих рядках. На третьому порівняйте другу ймовірність із першою: вища, нижча або та сама.",
    ))


def enumerate_rendering(text, language):
    """Read the displayed table and count discrete tickets independently."""
    _, _, priors, _, *tail = text.splitlines()
    first, second = re.fullmatch(r"P\(A=1\) = (\d+)/20, P\(B=1\) = (\d+)/20\.", priors).groups()
    cells = {}
    for line in tail[:4]:
        a, b, n = map(int, re.fullmatch(r"A=([01]), B=([01]): (\d+)/20", line).groups())
        if (a, b) in cells:
            raise ValueError("repeated displayed joint state")
        cells[a, b] = n
    header = "Спостереження" if language == "uk" else "Observed"
    effect = int(re.fullmatch(rf"{header}: E=([01])\.", tail[4])[1])
    return ticket_counts(int(first), int(second), cells, effect)


def ticket_counts(first, second, cells, effect):
    counts = [[0, 0], [0, 0]]
    for x, y, z in product(range(UNITS), repeat=3):
        a, b = int(x < first), int(y < second)
        if (z < cells[a, b]) == effect:
            counts[a][b] += 1
    return tuple(Fraction(on, off + on) for off, on in counts)


def signature(prior_a, prior_b, rates):
    # Canonicalize binary state relabeling of either cause and the effect.
    return min((UNITS - prior_a if x else prior_a, UNITS - prior_b if y else prior_b,
                tuple(UNITS - n if z else n for n in
                      (rates[2 * (a ^ x) + (b ^ y)] for a, b in product((0, 1), repeat=2))))
               for x, y, z in product((0, 1), repeat=3))


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as source:
        return [json.loads(line) for line in source]


def write(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as fp:
        for row in rows:
            fp.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode())
    return dict(rows=len(rows), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def sample_worlds(rng, size, seen, identity=signature):
    families = {"zero-present": (True, False), "zero-absent": (False, True), "nonzero-both": (False, False)}
    for family, zero in families.items():
        for index in range(size):
            while True:
                pa, pb = (rng.randrange(3, 18) for _ in range(2))
                rates = tuple(rng.randrange(1, 20) for _ in range(4))
                if rates[0] == rates[1] or rates[2] == rates[3]:
                    continue
                actual = tuple(direction(*posterior(pb, rates, e)) == 2 for e in (1, 0))
                key = identity(pa, pb, rates)
                if actual == zero and key not in seen:
                    seen.add(key)
                    break
            yield family, index, pa, pb, rates


def build(out):
    rng = random.Random(10126)
    seen, inputs, keys = set(), [], []
    for family, index, pa, pb, rates in sample_worlds(rng, 24, seen):
        world = f"shared-effect/{family}/{index:02d}"
        for swapped, effect, lang in product((False, True), (0, 1), LABELS):
            table = rates[2:] + rates[:2] if swapped else rates
            probabilities = posterior(pb, table, effect)
            text = prompt(lang, index % len(SETTINGS), pa, pb, table, effect)
            if enumerate_rendering(text, lang) != probabilities:
                raise ValueError(f"independent ticket count differs for {world}")
            ident = f"{world}/{int(swapped)}/{effect}/{lang}"
            inputs.append(dict(id=ident, prompt=text))
            keys.append(dict(id=ident, world_id=world, language=lang, family=family,
                             effect=effect, row_swap=swapped, priors=[pa, pb], table=table,
                             probabilities=[f"{p.numerator}/{p.denominator}" for p in probabilities],
                             direction=direction(*probabilities)))
    rng.shuffle(inputs)
    out.mkdir(exist_ok=True, parents=True)
    files = {"held-input.jsonl.gz": write(out / "held-input.jsonl.gz", inputs),
             "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", keys)}
    manifest = dict(split="held", license="CC0-1.0", source="Original binary shared-effect scenarios",
                    seed=10126, worlds=len(seen), directions=Counter(r["direction"] for r in keys), files=files)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def shortcut_outputs(row):
    prior_a, prior_b = row["priors"]
    rates = row["table"] if row["effect"] else [UNITS - p for p in row["table"]]
    off = (UNITS - prior_a) * rates[0] + prior_a * rates[2]
    on = (UNITS - prior_a) * rates[1] + prior_a * rates[3]
    marginal = Fraction(prior_b * on, prior_b * on + (UNITS - prior_b) * off)
    outputs = {}
    for name, probability in (("ignore_effect", Fraction(prior_b, UNITS)),
                              ("ignore_cause_observation", marginal)):
        value = f"{probability.numerator}/{probability.denominator}"
        outputs[name] = (value, value, LABELS[row["language"]][2])
    return outputs


def score(keys, predictions):
    by_id = {r["id"]: r for r in keys}
    answers = {}
    for prediction in predictions:
        ident, raw = prediction["id"], prediction["answer"]
        if ident in answers or ident not in by_id or not isinstance(raw, str):
            raise ValueError(f"invalid prediction: {ident}")
        answers[ident] = raw.strip().casefold().splitlines()
    fields, pairs, worlds = defaultdict(Counter), defaultdict(list), defaultdict(list)
    shortcuts = defaultdict(lambda: defaultdict(Counter))
    for ident, row in by_id.items():
        labels = LABELS[row["language"]]
        expected_direction = labels[row["direction"]]
        lines = answers.get(ident, [])
        first, second, verdict = lines if len(lines) == 3 else ("", "", "")
        verdict = verdict.removesuffix(".")
        flags = (first == row["probabilities"][0], second == row["probabilities"][1],
                 verdict == expected_direction)
        for cell in ("all", row["language"], row["family"], f"effect/{row['effect']}",
                     f"direction/{row['direction']}"):
            fields[cell].update(rows=1, first=flags[0], second=flags[1], direction=flags[2],
                                full=all(flags), missing=ident not in answers)
        # A shortcut can coincide with the gold answer. Count erroneous
        # matches separately and keep all submitted replies in the denominator.
        for name, (floor_first, floor_second, floor_verdict) in shortcut_outputs(row).items():
            both = first == floor_first and second == floor_second
            full_match = both and verdict == floor_verdict
            for cell in ("all", LABELS["en"][row["direction"]]):
                shortcuts[cell][name].update(
                    rows=1, submitted=ident in answers, three_lines=len(lines) == 3,
                    fraction_pair_matches=both, full_matches=full_match,
                    incorrect_full_matches=full_match and not all(flags),
                )
        pairs[row["world_id"], row["language"], row["effect"]].append(all(flags))
        worlds[row["world_id"]].append(all(flags))
    matches = {
        cell: {name: dict(counts, full_match_share=(
            counts["full_matches"] / counts["submitted"] if counts["submitted"] else None))
            for name, counts in by_name.items()}
        for cell, by_name in shortcuts.items()
    }
    return dict(fields=fields, shortcut_matches=matches,
                pairs=dict(total=len(pairs), complete=sum(len(p) == 2 and all(p) for p in pairs.values())),
                worlds=dict(total=len(worlds), complete=sum(len(w) == 8 and all(w) for w in worlds.values())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "data")
    scorer = sub.add_parser("score")
    scorer.add_argument("--predictions", type=Path, required=True)
    scorer.add_argument("--key", type=Path, default=HERE / "data/held-key.jsonl.gz")
    scorer.add_argument("--arm", help="Name of the evaluated arm")
    scorer.add_argument("--evidential-training", choices=("seen", "unseen", "unknown"), default="unknown")
    scorer.add_argument("--training-receipt", help="Pinned receipt or manifest supporting the exposure label")
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        if args.evidential_training != "unknown" and not (args.arm and args.training_receipt):
            parser.error("known evidential training exposure requires --arm and --training-receipt")
        report = score(read(args.key), read(args.predictions))
        report["arm"] = dict(name=args.arm, evidential_training=args.evidential_training,
                             training_receipt=args.training_receipt)
        print(json.dumps(report, sort_keys=True, indent=2))
