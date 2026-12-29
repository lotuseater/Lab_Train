"""Pair a numerical table with an ordinary-language rendering in new worlds."""

import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

from panel import (HERE, LABELS, direction, posterior, read, sample_worlds, score,
                   signature, ticket_counts, write)

PARENT = {
    "held-input.jsonl.gz": "5f4e47c13414d3a22a11d6fcfe8d813f272be340a0add403a291001ef36db734",
    "held-key.jsonl.gz": "41b33fb3966adb7afa419fb85857aa49e868d935bcc9408973e6886b549b7ae0",
}
SETTINGS = {
    "en": (
        ("a slow rehearsal", "a delayed sound check", "a late concert start"),
        ("a missed inspection", "a delayed delivery", "a workshop closure"),
        ("a loose wheel", "a low battery", "a stopped book cart"),
    ),
    "uk": (
        ("затягнуту репетицію", "запізнілу перевірку звуку", "пізній початок концерту"),
        ("пропущений огляд", "затриману доставку", "закриття майстерні"),
        ("розхитане колесо", "розряджену батарею", "зупинку бібліотечного візка"),
    ),
}
CONDITIONS = {
    "en": ("With neither condition present", "With only {b} recorded",
           "With only {a} recorded", "With both conditions present"),
    "uk": ("Коли немає жодної з цих умов", "Коли зафіксовано лише {b}",
           "Коли зафіксовано лише {a}", "Коли наявні обидві умови"),
}
RATES = {"en": "{lead}, we record {e} in {n} out of 20 cases.",
         "uk": "{lead}, {e} фіксують у {n} випадках із 20."}


def render(lang, setting, pa, pb, values, effect, surface, order):
    a, b, e = SETTINGS[lang][setting]
    if lang == "en":
        lead = (f"Consider two independent conditions: A is {a}, and B is {b}. "
                f"Before checking the outcome, A occurs in {pa} out of 20 cases and B in {pb} out of 20.")
        evidence = f"The outcome observed in this case was {'presence' if effect else 'absence'} of {e}."
        question = ("With this outcome observed, give the chance of B being present with A absent, then with A present. "
                    "Write each reduced fraction on its own line. On line three, compare the second chance with "
                    "the first using higher, lower, or same.")
        table_header = f"Rates for {e}: 1 means present and 0 means absent."
    else:
        lead = (f"Розгляньмо дві незалежні умови: A означає {a}, а B — {b}. "
                f"До перевірки результату A трапляється у {pa} випадках із 20, а B — у {pb} випадках із 20.")
        evidence = f"У цьому випадку {'спостерігали' if effect else 'не спостерігали'} {e}."
        question = ("З огляду на цей результат знайдіть імовірність B спочатку за відсутності A, а потім за наявності A. "
                    "Кожен нескоротний дріб запишіть в окремому рядку. У третьому рядку порівняйте другу "
                    "ймовірність із першою словами «вища», «нижча» або «та сама».")
        table_header = f"Частоти результату «{e}»: 1 означає наявність, а 0 — відсутність умови."
    if surface == "table":
        body = "\n".join((table_header, *(f"{i // 2}, {i % 2}: {values[i]} / 20" for i in order)))
    else:
        body = " ".join(RATES[lang].format(lead=CONDITIONS[lang][i].format(a=a, b=b), e=e, n=values[i])
                        for i in order)
    return "\n\n".join((lead, body, evidence, question))


def parse_and_count(text, lang, setting, surface):
    """Decode the displayed condition roles, then enumerate ticket outcomes."""
    header, body, observed, _ = text.split("\n\n")
    _, _, e = SETTINGS[lang][setting]
    priors = re.findall(r"(\d+) (?:out of 20|випадках із 20)", header)
    pa, pb = map(int, priors)
    if lang == "en":
        polarity = re.fullmatch(r"The outcome observed in this case was (presence|absence) of .+\.", observed)[1]
        effect = int(polarity == "presence")
    else:
        polarity = re.fullmatch(r"У цьому випадку (спостерігали|не спостерігали) .+\.", observed)[1]
        effect = int(polarity == "спостерігали")
    if surface == "table":
        entries = [tuple(map(int, re.fullmatch(r"([01]), ([01]): (\d+) / 20", line).groups()))
                   for line in body.splitlines()[1:]]
        cells = {(a, b): n for a, b, n in entries}
    else:
        cells = {}
        for sentence in body.rstrip(".").split(". "):
            clause, tail = sentence.split(", ", 1)
            if lang == "en":
                n = int(re.fullmatch(rf"we record {re.escape(e)} in (\d+) out of 20 cases", tail)[1])
                if clause == "With neither condition present":
                    cell = (0, 0)
                elif clause == "With both conditions present":
                    cell = (1, 1)
                else:
                    name = re.fullmatch(r"With only (.+) recorded", clause)[1]
                    branch = SETTINGS[lang][setting][:2].index(name)
                    cell = (1, 0) if branch == 0 else (0, 1)
            else:
                n = int(re.fullmatch(rf"{re.escape(e)} фіксують у (\d+) випадках із 20", tail)[1])
                if clause == "Коли немає жодної з цих умов":
                    cell = (0, 0)
                elif clause == "Коли наявні обидві умови":
                    cell = (1, 1)
                else:
                    name = re.fullmatch(r"Коли зафіксовано лише (.+)", clause)[1]
                    branch = SETTINGS[lang][setting][:2].index(name)
                    cell = (1, 0) if branch == 0 else (0, 1)
            if cell in cells:
                raise ValueError("duplicate prose condition")
            cells[cell] = n
    return ticket_counts(pa, pb, cells, effect)


def build(out):
    for name, pin in PARENT.items():
        if hashlib.sha256((HERE / "data" / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"changed #342 file: {name}")
    rng = random.Random(10201)
    def posterior_signature(_pa, pb, rates):
        # The first cause is conditioned on, so its prior does not affect either answer.
        return signature(10, pb, rates)

    seen = {posterior_signature(*r["priors"], r["table"]) for r in read(HERE / "data/held-key.jsonl.gz")}
    inputs, keys = [], []
    for family, i, pa, pb, rates in sample_worlds(rng, 12, seen, posterior_signature):
        setting = i % len(SETTINGS["en"])
        order = list(range(4))
        rng.shuffle(order)
        world = f"shared-effect-transfer/{family}/{i:02d}"
        for swapped, effect, lang in product((False, True), (0, 1), LABELS):
            table = rates[2:] + rates[:2] if swapped else rates
            result = posterior(pb, table, effect)
            pair = f"{world}/{int(swapped)}/{effect}/{lang}"
            for surface in ("prose", "table"):
                text = render(lang, setting, pa, pb, table, effect, surface, order)
                if parse_and_count(text, lang, setting, surface) != result:
                    raise ValueError(f"rendered oracle disagrees for {pair}/{surface}")
                ident = f"{pair}/{surface}"
                inputs.append(dict(id=ident, prompt=text))
                keys.append(dict(id=ident, world_id=world, pair_id=pair, language=lang,
                                 surface=surface, family=family, effect=effect, row_swap=swapped,
                                 priors=[pa, pb], table=table, direction=direction(*result),
                                 probabilities=[f"{p.numerator}/{p.denominator}" for p in result]))
    rng.shuffle(inputs)
    out.mkdir(exist_ok=True, parents=True)
    files = {"held-input.jsonl.gz": write(out / "held-input.jsonl.gz", inputs),
             "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", keys)}
    manifest = dict(split="held", license="CC0-1.0", seed=10201, worlds=36, parent_pins=PARENT,
                    source="Original bilingual accounts and fresh numerical worlds", files=files)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


def score_transfer(keys, predictions):
    lookup = {r["id"]: r for r in keys}
    by_surface = defaultdict(list)
    indexed = {}
    for row in predictions:
        ident = row["id"]
        if ident not in lookup or ident in indexed or not isinstance(row["answer"], str):
            raise ValueError(f"invalid prediction: {ident}")
        indexed[ident] = row["answer"]
        by_surface[lookup[ident]["surface"]].append(row)
    exact = defaultdict(dict)
    for row in keys:
        gold = [*row["probabilities"], LABELS[row["language"]][row["direction"]]]
        lines = indexed.get(row["id"], "").strip().casefold().splitlines()
        if len(lines) == 3:
            lines[-1] = lines[-1].removesuffix(".")
        exact[row["pair_id"]][row["surface"]] = lines == gold
    cells = defaultdict(Counter)
    for pair, variants in exact.items():
        if len(variants) != 2:
            raise ValueError(f"incomplete surface pair: {pair}")
        label = ("both" if all(variants.values()) else "table_only" if variants["table"]
                 else "prose_only" if variants["prose"] else "neither")
        for name in ("all", pair.rsplit("/", 1)[1]):
            cells[name].update(pairs=1, **{label: 1})
    return dict(by_surface={s: score([r for r in keys if r["surface"] == s], by_surface[s])
                            for s in ("table", "prose")}, paired=cells)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "transfer")
    grader = sub.add_parser("score")
    grader.add_argument("--predictions", type=Path, required=True)
    grader.add_argument("--key", type=Path, default=HERE / "transfer/held-key.jsonl.gz")
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        print(json.dumps(score_transfer(read(args.key), read(args.predictions)), sort_keys=True, indent=2))
