"""Build bilingual, matched sequential-draw questions with independent oracles."""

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
SEED = 8356292
WORLDS = 144
NAMES = "JKLMNPQ"
TEXT = {
    "en": (
        "Every ticket may have a stripe, a dot, both or neither. By type, the counts are {both} with both, {stripe} with only a stripe, {dot} with only a dot and {empty} with neither.",
        "Under plan {name}, put the first ticket back before the second draw.",
        "Under plan {name}, keep the first ticket out before the second draw.",
        "Each draw is uniform among the tickets then in the box. Use plan {name}.",
        "Given that the first ticket has a {first}, what is the probability that the second ticket has a {second}?",
        "Give a reduced fraction.",
    ),
    "uk": (
        "Кожен квиток може мати смужку, крапку, обидві позначки або жодної. Квитків з обома позначками {both}, лише зі смужкою {stripe}, лише з крапкою {dot}, без позначок {empty}.",
        "За планом {name} поверніть перший квиток перед другим витягуванням.",
        "За планом {name} залиште перший квиток зовні перед другим витягуванням.",
        "Щоразу всі квитки, які на той момент у скриньці, мають однакові шанси. Застосуйте план {name}.",
        "Якщо перший квиток має {first}, яка ймовірність, що другий квиток має {second}?",
        "Подайте нескоротний дріб.",
    ),
}
MARKS = {"en": ("stripe", "dot"), "uk": ("смужку", "крапку")}
FIELDS = {
    "both": r"\d+",
    "stripe": r"\d+",
    "dot": r"\d+",
    "empty": r"\d+",
    "name": "[A-Z][A-Z][0-9]{2}",
    "first": r"\w+",
    "second": r"\w+",
}
TYPE_MARKS = ((0, 1), (0,), (1,), ())


def capture(template, text):
    pattern = re.sub(
        r"\\\{(\w+)\\\}", lambda m: f"(?P<{m[1]}>{FIELDS[m[1]]})", re.escape(template)
    )
    match = re.fullmatch(pattern, text)
    if match is None:
        raise ValueError("unrecognized draw instruction")
    return match.groupdict()


def enumerate_visible(prompt, lang):
    counts, first_rule, second_rule, selection, question, output = prompt.splitlines()
    t = TEXT[lang]
    values = capture(t[0], counts)
    if first_rule.startswith(t[1].split("{name}")[0]) and first_rule.endswith(
        t[1].split("{name}")[1]
    ):
        returns = capture(t[1], first_rule)["name"]
        keeps = capture(t[2], second_rule)["name"]
    else:
        returns = capture(t[1], second_rule)["name"]
        keeps = capture(t[2], first_rule)["name"]
    selected = capture(t[3], selection)["name"]
    if returns == keeps or selected not in (returns, keeps) or output != t[5]:
        raise ValueError("inconsistent plan or output instruction")
    flags = capture(t[4], question)
    cond = MARKS[lang].index(flags["first"])
    target = MARKS[lang].index(flags["second"])
    tickets = [
        marks
        for key, marks in zip(
            ("both", "stripe", "dot", "empty"), TYPE_MARKS, strict=True
        )
        for _ in range(int(values[key]))
    ]
    successes = total = 0
    for i, first in enumerate(tickets):
        if cond not in first:
            continue
        for j, second in enumerate(tickets):
            if i == j and selected == keeps:
                continue
            total += 1
            successes += target in second
    return Fraction(successes, total)


def data():
    rng = random.Random(SEED)
    used_tables = set()
    for world in range(WORLDS):
        while True:
            both, stripe, dot, empty = (rng.randint(2, 14) for _ in range(4))
            tab = both, stripe, dot, empty
            n = sum(tab)
            if (
                tab not in used_tables
                and stripe != dot
                and both * n != (both + stripe) * (both + dot)
            ):
                break
        used_tables.add(tab)
        margins = both + stripe, both + dot
        selected, decoy = [f"Q{x}{rng.randrange(10, 99)}" for x in rng.sample(NAMES, 2)]
        return_first = bool(rng.randrange(2))
        world_id = hashlib.sha256(
            f"second-draw-world/{SEED}/{world}".encode()
        ).hexdigest()
        for lang, keep, direction in product(TEXT, range(2), range(2)):
            t = TEXT[lang]
            first, second = direction, 1 - direction
            return_rule = t[1].format(name=decoy if keep else selected)
            keep_rule = t[2].format(name=selected if keep else decoy)
            rules = (
                (return_rule, keep_rule) if return_first else (keep_rule, return_rule)
            )
            prompt = "\n".join(
                (
                    t[0].format(both=both, stripe=stripe, dot=dot, empty=empty),
                    *rules,
                    t[3].format(name=selected),
                    t[4].format(first=MARKS[lang][first], second=MARKS[lang][second]),
                    t[5],
                )
            )
            replacement = Fraction(margins[second], n)
            without = Fraction(
                margins[first] * margins[second] - both, margins[first] * (n - 1)
            )
            expected = without if keep else replacement
            if enumerate_visible(prompt, lang) != expected or without == replacement:
                raise ValueError(
                    "closed form, paired effect or ticket enumeration failed"
                )
            ident = hashlib.sha256(("second-draw-row/" + prompt).encode()).hexdigest()
            yield {"id": ident, "prompt": prompt}, {
                "id": ident,
                "world_id": world_id,
                "language": lang,
                "procedure": "without" if keep else "with",
                "direction": direction,
                "answer": str(expected),
                "always_replace": str(replacement),
                "same_ticket": str(Fraction(both, margins[first])),
                "delta_without_minus_with": str(without - replacement),
            }


def build(out):
    rows = sorted(data(), key=lambda r: r[0]["id"])
    if len({p["id"] for p, _ in rows}) != len(rows):
        raise ValueError("duplicate prompts")
    out.mkdir(parents=True, exist_ok=True)
    report = {
        "license": "CC0-1.0",
        "source": "Original bilingual ticket-draw questions",
        "seed": SEED,
        "worlds": WORLDS,
        "files": {},
        "paired_effect_signs_by_held_row": Counter(
            "increase" if Fraction(k["delta_without_minus_with"]) > 0 else "decrease"
            for _, k in rows
        ),
    }
    for i, name in enumerate(("held-input.jsonl.gz", "held-key.jsonl.gz")):
        plain = "".join(
            json.dumps(pair[i], sort_keys=True, ensure_ascii=False) + "\n"
            for pair in rows
        ).encode()
        zipped = gzip.compress(plain, mtime=0)
        (out / name).write_bytes(zipped)
        report["files"][name] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(zipped).hexdigest(),
        }
    (out / "MANIFEST.json").write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)
