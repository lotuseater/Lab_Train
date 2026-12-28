"""Freeze bilingual controls for wording, signed rule scope and named facts."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
ORACLE = HERE.parent / "reasoning-proof-panel-20261228" / "oracle.py"
spec = importlib.util.spec_from_file_location("scope_oracle", ORACLE)
logic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(logic)
SEED = 76547642
LABELS = {"en": ("true", "false", "unknown"), "uk": ("істина", "хиба", "невідомо")}
FORMS = ("canonical", "alternate")
NAMES = ("Lina", "Nora", "Mira", "Ola")
UK_NAMES = dict(zip(NAMES, ("Ліна", "Нора", "Міра", "Оля"), strict=True))
ATOM = r"[A-Z]{2}[2-9]"
RULE = {
    ("en", "canonical", False): "Every entry marked {a} also carries {b}.",
    ("en", "canonical", True): "No entry marked {a} carries {b}.",
    ("en", "alternate", False): "Being logged under {a} qualifies an entry for {b}.",
    (
        "en",
        "alternate",
        True,
    ): "Being logged under {a} rules out assigning {b} to that entry.",
    ("uk", "canonical", False): "Кожен запис із позначкою {a} також має позначку {b}.",
    ("uk", "canonical", True): "Жоден запис із позначкою {a} не має позначки {b}.",
    (
        "uk",
        "alternate",
        False,
    ): "Позначка {a} дає підставу присвоїти цьому запису позначку {b}.",
    (
        "uk",
        "alternate",
        True,
    ): "Позначка {a} виключає присвоєння цьому запису позначки {b}.",
}
FACT = {
    ("en", "canonical", False): "The entry for {n} carries {b}.",
    ("en", "canonical", True): "The entry for {n} does not carry {b}.",
    ("en", "alternate", False): "For {n} only: the register confirms label {b}.",
    (
        "en",
        "alternate",
        True,
    ): "For {n} only: the register explicitly excludes label {b}.",
    ("uk", "canonical", False): "Запис на ім’я {n} має позначку {b}.",
    ("uk", "canonical", True): "Запис на ім’я {n} не має позначки {b}.",
    (
        "uk",
        "alternate",
        False,
    ): "Лише для запису на ім’я {n}: журнал підтверджує позначку {b}.",
    (
        "uk",
        "alternate",
        True,
    ): "Лише для запису на ім’я {n}: журнал явно виключає позначку {b}.",
}


def regex(template):
    return re.compile(
        re.escape(template)
        .replace(r"\{a\}", f"({ATOM})")
        .replace(r"\{b\}", f"({ATOM})")
        .replace(r"\{n\}", r"(\w+)")
    )


RULE_PATTERNS = {key: regex(value) for key, value in RULE.items()}
FACT_PATTERNS = {key: regex(value) for key, value in FACT.items()}


def evaluate(prompt, lang, form, target, subject, proof_depth):
    _, *sentences, question = prompt.splitlines()
    ask = re.search(rf"\b({ATOM})\b", question)
    if ask[0] != target or not re.search(rf"\b{subject}\b", question):
        raise ValueError("query did not preserve its target")
    rules, facts = [], []
    atoms = {target: 1}
    for sentence in sentences:
        for neg in (False, True):
            match = RULE_PATTERNS[lang, form, neg].fullmatch(sentence)
            if match:
                a, b = match.groups()
                atoms.setdefault(a, len(atoms) + 1)
                atoms.setdefault(b, len(atoms) + 1)
                rules.append((a, b, neg))
                break
            match = FACT_PATTERNS[lang, form, neg].fullmatch(sentence)
            if match:
                name, b = match.groups()
                atoms.setdefault(b, len(atoms) + 1)
                if name == subject:
                    facts.append((b, neg))
                break
        else:
            raise ValueError(f"unreadable rendered clause: {sentence}")
    formal_facts = [(-1 if neg else 1) * atoms[b] for b, neg in facts]
    formal_rules = [((atoms[a],), (-1 if neg else 1) * atoms[b]) for a, b, neg in rules]
    reached = logic.minimum_rounds(formal_facts, formal_rules)
    outcome = 0 if 1 in reached else 1 if -1 in reached else 2
    logic.audit(formal_facts, formal_rules, outcome, proof_depth)
    return outcome


def generate():
    rng = random.Random(SEED)
    vocabulary = [f"{x}{y}{n}" for x in "KLMN" for y in "ABCDGH" for n in range(2, 10)]
    for w in range(48):
        depth = 2 + w % 4
        ids = rng.sample(vocabulary, 2 * depth + 4)
        before = ids[:depth]
        after = ids[depth : depth * 2]
        goal, decoy, unused, spare = ids[-4:]
        people = rng.sample(NAMES, len(NAMES))
        rules = [
            (a, b, False) for lane in (before, after) for a, b in zip(lane, lane[1:])
        ]
        raw_facts = [
            (people[0], before[0], False),
            (people[1], after[0], False),
            (people[2], unused, False),
            (people[2], spare, True),
            (people[3], goal, True),
        ]
        permutation = rng.sample(
            range(len(rules) + 4 + len(raw_facts)), len(rules) + 4 + len(raw_facts)
        )
        world = f"rule-scope-language-{w:03d}"
        for lang, form, relevant, distractor in product(LABELS, FORMS, (0, 1), (0, 1)):

            def name(n):
                return n if lang == "en" else UK_NAMES[n]

            edges = [
                *rules,
                (before[-1], goal, bool(relevant)),
                (after[-1], goal, not relevant),
                (before[-1], decoy, bool(distractor)),
                (after[-1], decoy, not distractor),
            ]
            sentences = [RULE[lang, form, neg].format(a=a, b=b) for a, b, neg in edges]
            sentences.extend(
                FACT[lang, form, neg].format(n=name(n), b=b) for n, b, neg in raw_facts
            )
            heading = (
                (
                    "Community workshop register"
                    if lang == "en"
                    else "Журнал громадської майстерні"
                )
                if w % 2
                else (
                    "Craft display register"
                    if lang == "en"
                    else "Журнал виставки виробів"
                )
            )
            for query in range(3):
                subject = name(people[query])
                ask = (
                    f"Does the entry for {subject} carry {goal}? Answer true, false or unknown under the given statements."
                    if lang == "en"
                    else f"Чи має запис на ім’я {subject} позначку {goal}? За наведеними твердженнями напишіть істина, хиба або невідомо."
                )
                prompt = "\n".join((heading, *(sentences[i] for i in permutation), ask))
                result = evaluate(prompt, lang, form, goal, subject, depth)
                expected = (query ^ relevant) if query < 2 else 2
                if result != expected:
                    raise ValueError("constructed and rendered signs differ")
                ident = f"{world}-{lang}-{form}-{relevant}{distractor}{query}"
                yield {"id": ident, "prompt": prompt}, {
                    "id": ident,
                    "group_id": world,
                    "language": lang,
                    "form": form,
                    "target": query,
                    "relevant": relevant,
                    "distractor": distractor,
                    "label": LABELS[lang][result],
                    "verdict": LABELS["en"][result],
                    "matched_depth": depth,
                    "proof_depth": depth if result != 2 else None,
                }


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    inputs, keys = [], []
    bags = defaultdict(set)
    for row, key in generate():
        inputs.append(row)
        keys.append(key)
        group = tuple(
            key[field] for field in ("group_id", "language", "form", "target")
        )
        bags[group].add(tuple(sorted(re.findall(r"\w+|[^\w\s]", row["prompt"]))))
    if any(len(bag) != 1 for bag in bags.values()):
        raise ValueError("sign swap changed word bag")
    files = {}
    for name, data in (("dev-input", inputs), ("dev-key", keys)):
        payload = "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in data
        ).encode()
        zipped = gzip.compress(payload, mtime=0)
        file = out / f"{name}.jsonl.gz"
        file.write_bytes(zipped)
        files[file.name] = hashlib.sha256(zipped).hexdigest()
    manifest = {
        "license": "CC0-1.0",
        "seed": SEED,
        "source": "Original synthetic civilian register rules",
        "worlds": 48,
        "rows": len(inputs),
        "verdicts": Counter(k["verdict"] for k in keys),
        "oracle_sha256": hashlib.sha256(ORACLE.read_bytes()).hexdigest(),
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
