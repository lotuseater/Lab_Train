"""Build and verify bilingual controls for condition direction and complementary states."""

import argparse
from collections import Counter
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEEDS = {"train": 791401, "held": 791407}
SIZES = {"train": 36, "held": 18}
STATES = ("2", "7")
LABELS = {
    "en": {"true": "true", "false": "false", "unknown": "unknown"},
    "uk": {"true": "істина", "false": "хиба", "unknown": "невідомо"},
}
# The same arrow has a different authored register in each split.
TEXT = {
    ("train", "en"): (
        "A school lab lists exactly three samples: {names}. Each sample has two readings. Each reading is either 2 or 7. The rule applies separately to every sample.",
        "If the reading at {a} is {s}, the reading at {b} is {t}.",
        "The sheet gives {name} a reading of {v} at {col}.",
        "Does any listed sample have a reading of {v} at {col}?",
        "Do none of the listed samples have a reading of {v} at {col}?",
        "Give true, false or unknown according to the records.",
    ),
    ("train", "uk"): (
        "Шкільна лабораторія внесла до списку рівно три зразки: {names}. Для кожного зразка є два покази, кожен із яких дорівнює 2 або 7. Правило діє для кожного зразка окремо.",
        "Якщо показ біля позначки {a} дорівнює {s}, то показ біля позначки {b} дорівнює {t}.",
        "У таблиці для зразка {name} біля позначки {col} записано {v}.",
        "Чи має хоча б один зразок зі списку показ {v} біля позначки {col}?",
        "Чи справді жоден зразок зі списку не має показу {v} біля позначки {col}?",
        "Відповідайте «істина», «хиба» або «невідомо» за цими записами.",
    ),
    ("held", "en"): (
        "A workshop log covers these three samples and no others: {names}. The two readings on each sample can only be 2 or 7. Use this one rule for each sample on its own.",
        "A reading of {s} at mark {a} guarantees a reading of {t} at mark {b}.",
        "On sample {name}, mark {col} has reading {v}.",
        "Is there at least one sample in the log with reading {v} at mark {col}?",
        "Is the set of samples with reading {v} at mark {col} empty?",
        "Answer true, false or unknown. Use only the information in the log.",
    ),
    ("held", "uk"): (
        "У журналі майстерні є лише ці три зразки: {names}. Кожен із двох показів зразка може дорівнювати лише 2 або 7. Це правило застосовується до кожного зразка окремо.",
        "Показ {s} біля мітки {a} гарантує, що біля мітки {b} показ дорівнює {t}.",
        "На зразку {name} біля мітки {col} зафіксовано показ {v}.",
        "Чи є в журналі бодай один зразок із показом {v} біля мітки {col}?",
        "Чи порожня множина зразків із показом {v} біля мітки {col}?",
        "Дайте відповідь «істина», «хиба» або «невідомо», спираючись лише на журнал.",
    ),
}
EXPLANATIONS = {
    "en": {
        "true": (
            "The rule forces the listed reading in one sample.",
            "The records rule out the listed reading in every sample.",
        ),
        "false": (
            "The records rule out the listed reading in every sample.",
            "One sample is forced to have the listed reading.",
        ),
        "unknown": ("One sample can have either reading under the rule.",) * 2,
    },
    "uk": {
        "true": (
            "За правилом один зі зразків обов’язково має зазначений показ.",
            "Записи виключають зазначений показ для кожного зразка.",
        ),
        "false": (
            "Записи виключають зазначений показ для кожного зразка.",
            "Один зі зразків обов’язково має зазначений показ.",
        ),
        "unknown": ("Для одного зі зразків правило допускає обидва покази.",) * 2,
    },
}


def opposite(value):
    return STATES[1 - STATES.index(value)]


FIELDS = {
    "names": r"[A-Z0-9]+(?:, [A-Z0-9]+){2}",
    "a": r"[A-Z0-9]+",
    "b": r"[A-Z0-9]+",
    "col": r"[A-Z0-9]+",
    "name": r"[A-Z0-9]+",
    "s": "[27]",
    "t": "[27]",
    "v": "[27]",
}


def match(template, line):
    pattern = re.sub(
        r"\\\{(\w+)\\\}", lambda m: f"(?P<{m[1]}>{FIELDS[m[1]]})", re.escape(template)
    )
    result = re.fullmatch(pattern, line)
    return result.groupdict() if result else None


def parsed_verdict(prompt, templates):
    """Enumerate all binary assignments from the visible record."""
    head, *body, query, instruction = prompt.splitlines()
    samples = match(templates[0], head)["names"].split(", ")
    assert instruction == templates[5]
    rule, facts = None, {}
    for line in body:
        parsed_rule = match(templates[1], line)
        if parsed_rule:
            assert rule is None
            rule = parsed_rule
        else:
            fact = match(templates[2], line)
            key = fact["name"], fact["col"]
            assert key not in facts
            facts[key] = fact["v"]
    asked = match(templates[3], query)
    none = asked is None
    if none:
        asked = match(templates[4], query)
    a, b, s, t = (rule[field] for field in ("a", "b", "s", "t"))
    assert a != b and set(facts) <= set(product(samples, (a, b)))
    assert asked["col"] in (a, b)
    possible = set()
    for values in product(STATES, repeat=2 * len(samples)):
        readings = dict(zip(product(samples, (a, b)), values))
        if any(readings[key] != value for key, value in facts.items()):
            continue
        if any(readings[name, a] == s and readings[name, b] != t for name in samples):
            continue
        exists = any(readings[name, asked["col"]] == asked["v"] for name in samples)
        possible.add(exists != none)
    return {
        frozenset({True}): "true",
        frozenset({False}): "false",
        frozenset({False, True}): "unknown",
    }[frozenset(possible)]


def rows(split):
    rng = random.Random(SEEDS[split])
    prefix = "Z" if split == "train" else "V"
    for world in range(SIZES[split]):
        probe, *rest = rng.sample([f"{prefix}{n}" for n in range(11, 99)], 3)
        names = [probe, *rest]
        rng.shuffle(names)
        a, b = rng.sample([f"{prefix}{letter}" for letter in "CDEFGHJK"], 2)
        s, t = rng.choices(STATES, k=2)
        lines = list(range(4))
        rng.shuffle(lines)
        group = f"direction-{split}-{world:02d}"
        for lang, reverse, complement, none in product(LABELS, (0, 1), (0, 1), (0, 1)):
            template = TEXT[split, lang]
            origin, dest = ((b, t), (a, s)) if reverse else ((a, s), (b, t))
            visible = [
                template[1].format(a=origin[0], s=origin[1], b=dest[0], t=dest[1])
            ]
            visible.append(
                template[2].format(
                    name=probe, col=a, v=opposite(s) if complement else s
                )
            )
            visible.extend(
                template[2].format(name=name, col=b, v=opposite(t)) for name in rest
            )
            prompt = "\n".join(
                [
                    template[0].format(names=", ".join(names)),
                    *(visible[i] for i in lines),
                    template[3 + none].format(col=b, v=t),
                    template[5],
                ]
            )
            # Direct argument for a one-open-sample design: forward application
            # forces existence, or the reversed rule prevents it by contraposition.
            if reverse != complement:
                verdict = "unknown"
            else:
                verdict = "true" if reverse == none else "false"
            if parsed_verdict(prompt, template) != verdict:
                raise ValueError(f"oracle disagreement in {group}")
            ident = f"{group}-{lang}-{reverse}{complement}{none}"
            yield (
                {"id": ident, "prompt": prompt},
                {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "reverse": reverse,
                    "complement": complement,
                    "none": none,
                    "verdict": verdict,
                    "label": LABELS[lang][verdict],
                },
            )


def encode(records):
    return gzip.compress(
        "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
            for row in records
        ).encode("utf-8"),
        mtime=0,
    )


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "license": "CC0-1.0",
        "source": "Original bilingual sample logs",
        "seeds": SEEDS,
        "worlds": SIZES,
        "files": {},
        "census": {},
    }
    for split in SIZES:
        pairs = list(rows(split))
        if split == "train":
            exports = {
                "train": [
                    {
                        **p,
                        "response": k["label"]
                        + "\n"
                        + EXPLANATIONS[k["language"]][k["verdict"]][k["none"]],
                        "topic": "logic",
                        "language": k["language"],
                        "group_id": k["group_id"],
                        "source_family": "conditional-direction",
                    }
                    for p, k in pairs
                ]
            }
        else:
            exports = {
                "held-input": [p for p, _ in pairs],
                "held-key": [k for _, k in pairs],
            }
        manifest["census"][split] = Counter(k["verdict"] for _, k in pairs)
        for name, records in exports.items():
            filename = name + ".jsonl.gz"
            blob = encode(records)
            (out / filename).write_bytes(blob)
            manifest["files"][filename] = {
                "sha256": hashlib.sha256(blob).hexdigest(),
                "rows": len(records),
            }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)
