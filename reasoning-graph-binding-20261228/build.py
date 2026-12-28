"""Build bilingual graph-binding crosses and measure shortcut ceilings."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re
import runpy
import string

ROOT = Path(__file__).resolve().parent
ORACLE = ROOT.parent / "reasoning-proof-panel-20261228" / "oracle.py"
ORACLE_SHA = "f561fe77f227b560a6edc520f70cf5ae773013738b9e51d71f3df2be127e7868"
DOMAINS = {
    "museum": ("A museum counted visitors in three pairs of rooms.", "У музеї порахували відвідувачів у трьох парах залів."),
    "bakery": ("A bakery counted loaves in three pairs of baskets.", "У пекарні порахували буханці у трьох парах кошиків."),
    "repair": ("A repair café counted donations in three pairs of boxes.", "У ремонтному кафе порахували пожертви у трьох парах коробок."),
}
LANGUAGES = ("en", "uk")
LABELS = {"en": ("True", "False", "Unknown"), "uk": ("Так", "Ні", "Невідомо")}
KINDS = ("true", "false", "unknown")
BITS = tuple(product((0, 1), repeat=2))
OPAQUE = tuple(f"{letter}{number:02}" for letter in string.ascii_uppercase for number in range(10, 99))


def digest(data):
    return hashlib.sha256(data).hexdigest()


if digest(ORACLE.read_bytes()) != ORACLE_SHA:
    raise ValueError("baseline oracle source mismatch")
_oracle = runpy.run_path(str(ORACLE))
minimum_rounds = _oracle["minimum_rounds"]
clausal_verdict = _oracle["clausal_verdict"]


def diagram(depth, held, rng):
    """Reserve operand positions, then fill in signed routes per case."""
    next_atom = 5
    first, second = (2, 3), (4, 5)
    known, rules = [], []

    def fresh():
        nonlocal next_atom
        next_atom += 1
        return next_atom

    def rail(start, count):
        for _ in range(count):
            end = fresh()
            rules.append(((start,), end))
            start = end
        return start

    if held:
        # Vary which of the two inputs supplies the long conjunctive proof.
        lengths = [depth - 2, rng.randrange(depth - 1)]
        if rng.randrange(2):
            lengths.reverse()
        first = tuple(rail(value, lengths[0]) for value in first)
        second = tuple(rail(value, lengths[1]) for value in second)
        anchors = fresh(), fresh()
        known.extend(anchors)
        family = "parallel_rails_distinct_anchors"
    else:
        anchors = (fresh(),) * 2
        known.append(anchors[0])
        family = "shared_anchor_serial_routes"

    left, right = fresh(), fresh()
    join_at = len(rules)
    if held:
        tails = left, right
    else:
        tails = rail(left, depth - 2), rail(right, depth - 2)

    # Plausible but irrelevant rule in every world.
    rules.append(((fresh(),), fresh()))
    order = list(range(len(rules) + 4))
    rng.shuffle(order)

    def apply(m1, m2, endpoint):
        joins = [
            ((anchors[0], first[m1], second[m2]), left),
            ((anchors[1], first[1 - m1], second[1 - m2]), right),
        ]
        exits = [((anchors[0], tails[endpoint]), 1), ((anchors[1], tails[1 - endpoint]), -1)]
        instance = rules[:join_at] + joins + rules[join_at:] + exits
        return [instance[index] for index in order]

    return apply, known, family, next_atom


def sample_pairs(held, rng):
    result = []
    for _ in range(2):
        if held:
            divisor = rng.randint(2, 7)
            good = divisor * rng.randint(2, 8)
            bad = rng.choice([number for number in range(3, 58) if number % divisor])
        else:
            divisor = None
            good = rng.randint(2, 40)
            bad = good + rng.randint(2, 17)
        result.append(((good, bad), divisor))
    a, b = rng.sample(range(3, 58), 2)
    return result, (a, b)


def law(language, literal, codes):
    code = codes[abs(literal)]
    yes, no = ("holds", "fails") if language == "en" else ("істинне", "хибне")
    return f"{code} {yes if literal > 0 else no}"


def render(lang, domain, names, measured, specs, distraction, known, rules, layout):
    en = lang == "en"
    lines = [DOMAINS[domain][0 if en else 1]]
    for index, ((a, b), (_, divisor)) in enumerate(zip(measured, specs), 1):
        pos, neg = (names[2], names[3]) if index == 1 else (names[4], names[5])
        if en:
            lines.append(f"Pair {index}: {a}, {b}.")
            test = f"the first count is divisible by {divisor}" if divisor else "the first count is smaller"
            lines.append(f"For pair {index}, exactly one label holds. {pos} holds when {test}. Otherwise {neg} holds.")
        else:
            lines.append(f"Пара {index}: {a}, {b}.")
            test = f"перше число ділиться на {divisor} без остачі" if divisor else "перше число менше"
            lines.append(f"У парі {index} істинна рівно одна позначена умова. {pos} істинне, якщо {test}. Інакше {neg} істинне.")
    a, b = distraction[::-1] if layout else distraction
    lines.append(f"Spare counts: {a}, {b}." if en else f"Додаткові числа: {a}, {b}.")
    lines.extend(law(lang, value, names) + "." for value in known)
    evidence = "\n".join(lines)
    clauses = []
    for body, head in (reversed(rules) if layout else rules):
        antecedents = (" and " if en else " і ").join(law(lang, value, names) for value in body)
        conclusion = law(lang, head, names)
        if en:
            clauses.append(f"{conclusion} whenever {antecedents}." if specs[0][1]
                           else f"If {antecedents}, then {conclusion}.")
        else:
            clauses.append(f"{conclusion} за умови, що {antecedents}." if specs[0][1]
                           else f"Якщо {antecedents}, то {conclusion}.")
    question = (f"Does {names[1]} hold? Answer True if it follows, False if its negation follows, or Unknown otherwise."
                if en else f"Чи істинне {names[1]}? Напишіть «Так», якщо це випливає, «Ні», якщо випливає заперечення, "
                "або «Невідомо» в решті випадків.")
    block = "\n".join(f"- {row}" for row in clauses) if layout else " ".join(clauses)
    return "\n\n".join((evidence, block, question)), (evidence, question)


def worked(lang, names, measured_facts, rounds, value):
    en = lang == "en"
    facts = ", ".join(law(lang, literal, names) for literal in measured_facts)
    out = [LABELS[lang][value], f"Arithmetic establishes {facts}." if en
           else f"Арифметична перевірка дає: {facts}."]
    if value == 2:
        out.append(f"Closing the visible rules derives neither {names[1]} nor its negation." if en
                   else f"З наведених правил не випливає ані {names[1]}, ані його заперечення.")
        return "\n".join(out)
    used = set()

    def trace(literal):
        depth, body = rounds[literal]
        if depth == 0 or literal in used:
            return
        used.add(literal)
        for parent in body:
            trace(parent)
        text = (" and " if en else " і ").join(law(lang, parent, names) for parent in body)
        conclusion = law(lang, literal, names)
        out.append(f"Since {text}, infer that {conclusion}." if en else f"З умов «{text}» випливає, що {conclusion}.")

    trace(1 if value == 0 else -1)
    return "\n".join(out)


def word_bag(prompt):
    return tuple(sorted(Counter(re.findall(r"[^\W_]+", prompt.casefold())).items()))


def feature_vectors(prompt, evidence):
    return {
        "no_graph": evidence,
        "word_number_bag": word_bag(prompt),
        "ordered_without_identifiers": re.sub(r"\b[A-Z][0-9]{2}\b", "<code>", prompt),
    }


def cases(group, depth, domain, held, seed):
    rng = random.Random(int(digest(f"{seed}/{group}".encode()), 16))
    make_rules, known, family, size = diagram(depth, held, rng)
    specs, distraction = sample_pairs(held, rng)
    names = dict(enumerate(rng.sample(OPAQUE, size), 1))
    first_antecedents = None
    for b1, b2 in BITS:
        values = (b1, b2)
        measured = [pair if bit == 0 else pair[::-1] for bit, (pair, _) in zip(values, specs)]
        observed = [int(not (first % divisor == 0 if divisor else first < second))
                    for (first, second), (_, divisor) in zip(measured, specs)]
        if tuple(observed) != values:
            raise ValueError("arithmetic fact mismatch")
        measured_facts = [2 + b1, -(3 - b1), 4 + b2, -(5 - b2)]
        facts = known + measured_facts
        for (m1, m2), endpoint in product(BITS, (0, 1)):
            rules = make_rules(m1, m2, endpoint)
            rounds = minimum_rounds(facts, rules)
            if any(-literal in rounds for literal in rounds):
                raise ValueError("contradictory full world")
            actual = 0 if 1 in rounds else 1 if -1 in rounds else 2
            hits = (b1 == m1, b2 == m2)
            expected = endpoint if all(hits) else 1 - endpoint if not any(hits) else 2
            proof_depth = None if actual == 2 else rounds[1 if actual == 0 else -1][0]
            if expected != actual or clausal_verdict(facts, rules) != actual or (proof_depth is not None and proof_depth != depth):
                raise ValueError("binding verdict or proof depth mismatch")
            projection = [((body[0],), head) for body, head in rules]
            if first_antecedents is None:
                first_antecedents = projection
            elif projection != first_antecedents:
                raise ValueError("a graph binding moved a first antecedent")
            unary = minimum_rounds(facts, projection)
            if not {1, -1} <= unary.keys():
                raise ValueError("first-only baseline must conflict")
            cell = [b1, b2, m1, m2, endpoint]
            for lang, layout in product(LANGUAGES, (False, True) if held else (False,)):
                variant = "layout" if layout else "base"
                identifier = "binding28-" + digest(f"{group}/{cell}/{lang}/{variant}".encode())[:24]
                prompt, evidence = render(lang, domain, names, measured, specs, distraction, known, rules, layout)
                key = {"id": identifier, "group_id": group, "language": lang, "variant": variant,
                       "domain": domain, "family": family, "cell": cell, "design_depth": depth,
                       "proof_depth": proof_depth, "label": KINDS[actual], "answer": LABELS[lang][actual]}
                yield key, prompt, evidence, worked(lang, names, measured_facts, rounds, actual)


def write(out, name, rows):
    raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
    path = out / name
    with path.open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as archive:
            archive.write(raw)
    return {"rows": len(rows), "sha256_gzip": digest(path.read_bytes()), "sha256_uncompressed": digest(raw)}


def collapse_bound(vectors):
    return {
        name: {"max_rows_right": sum(max(labels.values()) for labels in cells.values()),
               "mixed_label_cells": sum(len(labels) > 1 for labels in cells.values()),
               "cells": len(cells)}
        for name, cells in vectors.items()
    }


def build(out, seed, train, held):
    out.mkdir(parents=True, exist_ok=True)
    files, summaries, prompts_seen, ids_seen = {}, {}, set(), set()
    for split, count in (("train", train), ("held", held)):
        prompts, keys, summary = [], [], Counter()
        vectors = defaultdict(dict)
        is_held = split == "held"
        for domain, depth, number in product(DOMAINS, range(2, 7), range(count)):
            group = f"graph28-{split}-{domain}-{depth}-{number:04}"
            summary["groups"] += 1
            for key, prompt, evidence, response in cases(group, depth, domain, is_held, seed):
                normalized = " ".join(prompt.casefold().split())
                if normalized in prompts_seen or key["id"] in ids_seen:
                    raise ValueError("duplicate prompt or row ID")
                prompts_seen.add(normalized)
                ids_seen.add(key["id"])
                summary.update({"rows": 1, key["label"]: 1, "cnf_checked": 1, "unary_conflict": 1})
                for name, feature in feature_vectors(prompt, evidence).items():
                    cell = (group, key["language"], key["variant"], feature)
                    vectors[name].setdefault(cell, Counter())[key["label"]] += 1
                if is_held:
                    prompts.append({"id": key["id"], "prompt": prompt})
                    keys.append(key)
                else:
                    prompts.append({k: key[k] for k in ("id", "group_id", "language", "domain")}
                                   | {"prompt": prompt, "response": response})
        bounds = collapse_bound(vectors)
        renders = summary["groups"] * len(LANGUAGES) * (2 if is_held else 1)
        require_cells = {"no_graph": 4, "word_number_bag": 1, "ordered_without_identifiers": 4}
        if any(bounds[name]["cells"] != renders * expected for name, expected in require_cells.items()):
            raise ValueError("feature vector fission within a complete cross")
        if any(result["max_rows_right"] * 2 != summary["rows"]
               or result["mixed_label_cells"] != result["cells"] for result in bounds.values()):
            raise ValueError("a shortcut ceiling or within-cell label contrast regressed")
        # Mix worlds and cells for evaluation rather than exporting a depth prefix.
        prompts.sort(key=lambda row: row["id"])
        if is_held:
            keys.sort(key=lambda row: row["id"])
            files["held-input.jsonl.gz"] = write(out, "held-input.jsonl.gz", prompts)
            files["held-key.jsonl.gz"] = write(out, "held-key.jsonl.gz", keys)
        else:
            files["train.jsonl.gz"] = write(out, "train.jsonl.gz", prompts)
        summaries[split] = {"counts": summary, "shortcut_ceilings": bounds,
                            "max_complete_worlds_with_each_shortcut": 0}
    manifest = {"schema": "lab_train.graph_binding_cross.v1", "seed": seed,
                "groups_per_domain_depth": {"train": train, "held": held},
                "provenance": "Original controlled bilingual civilian arithmetic and signed-rule templates.",
                "licence": "CC0-1.0", "audits": summaries, "files": files,
                "source_sha256": {"build.py": digest(Path(__file__).read_bytes()),
                                  "../reasoning-proof-panel-20261228/oracle.py": ORACLE_SHA}}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=2026122804)
    parser.add_argument("--train", type=int, default=8)
    parser.add_argument("--held", type=int, default=4)
    args = parser.parse_args()
    if min(args.train, args.held) < 1:
        parser.error("group counts must be positive")
    build(args.out, args.seed, args.train, args.held)


if __name__ == "__main__":
    main()
