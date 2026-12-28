"""Build a bilingual, grouped signed-rule training candidate and public holdout."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import random
import string

from oracle import audit

DEPTHS = range(1, 7)
LANGUAGES = ("en", "uk")
DOMAINS = {
    "library": {"en": ("library folder", "classification label"), "uk": ("бібліотечна папка", "мітку класифікації")},
    "garden": {"en": ("garden seedling", "care designation"), "uk": ("саджанець", "позначку догляду")},
    "theatre": {"en": ("theatre costume", "wardrobe tag"), "uk": ("театральний костюм", "мітку гардероба")},
}
ANSWERS = {"en": ("True", "False", "Unknown"), "uk": ("Так", "Ні", "Невідомо")}
VARIANTS = ("base", "adjacency", "rename", "layout")
ROOT = Path(__file__).resolve().parent


def stable_seed(*parts):
    return int.from_bytes(hashlib.sha256(repr(parts).encode()).digest()[:16], "big")


def make_world(rng, depth, held):
    """Build three traversable paths with an unasserted source for the inert rule."""
    next_atom = 1

    def atom():
        nonlocal next_atom
        next_atom += 1
        return rng.choice((-1, 1)) * next_atom

    sources = [atom() for _ in range(3)]
    guards = [atom() for _ in range(rng.randint(3, 5))]
    dormant, inert, other_end = atom(), atom(), atom()
    targets = [1, -1, other_end]
    rng.shuffle(targets)
    rules = []
    for source, target in zip(sources, targets):
        previous = source
        fork = rng.randrange(depth - 1) if held and depth > 1 else -1
        for step in range(depth):
            result = target if step == depth - 1 else atom()
            body = (previous,)
            if step == fork:
                parallel = atom()
                rules.append(((previous, rng.choice(guards)), parallel))
            if step == fork + 1 and fork >= 0:
                body = (previous, parallel)
            elif held and depth == 1:
                guard = rng.choice(guards)
                rules.append(((previous, -guard), result))
                body = (previous, guard)
            elif rng.random() < 0.65:
                body = (previous, rng.choice(guards))
            rules.append((body, result))
            previous = result

    # One background implication has a real effect but neither output is queried.
    extra = atom()
    rules.append(((rng.choice(guards),), extra))
    # Inactive antecedents give some background rules no effect.
    rules.extend((((atom(),), extra), ((atom(), rng.choice(guards)), inert)))
    inert_rule = ((dormant,), inert)
    rng.shuffle(rules)
    insert_at = rng.randrange(len(rules) + 1)
    rules.insert(insert_at, inert_rule)
    shuffled = rules.copy()
    rng.shuffle(shuffled)
    layout_order = [rules.index(rule) for rule in shuffled]
    assert len(set(rules)) == len(rules)
    return sources, guards, targets, rules, insert_at, layout_order, next_atom


def codebook(rng, count):
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    codes = list(dict.fromkeys(
        "".join(rng.choices(chars, k=3)) for _ in range(count * 3)
    ))
    if len(codes) < count:
        raise ValueError("identifier pool exhausted")
    return dict(enumerate(codes[:count], start=1))


def literal(language, value, codes):
    code = codes[abs(value)]
    if language == "en":
        return f"has “{code}”" if value > 0 else f"lacks “{code}”"
    return f"має «{code}»" if value > 0 else f"не має «{code}»"


def render(language, domain, held, name, codes, facts, rules, layout):
    noun, tag = DOMAINS[domain][language]

    def phrase(value):
        return literal(language, value, codes)

    if language == "en":
        title = f"Here are {tag} entries and rules for the {noun} named {name}."
        evidence = [f"The record says it {phrase(value)}." if held
                    else f"It {phrase(value)}." for value in facts]
        instructions = (
            f"Does it have “{codes[1]}”? Start with True if it follows, "
            "False if its absence follows, or Unknown if neither follows."
        )
        clauses = []
        for body, head in rules:
            conditions = " and ".join(phrase(value) for value in body)
            if held:
                clauses.append(f"It {phrase(head)} whenever it {conditions}.")
            else:
                clauses.append(f"If it {conditions}, then it {phrase(head)}.")
    else:
        title = f"Об’єкт «{name}» — {noun}. Тут наведено факти й правила щодо міток цього об’єкта."
        evidence = [f"У записі вказано: об’єкт {phrase(value)}." if held
                    else f"Об’єкт {phrase(value)}." for value in facts]
        instructions = (
            f"Чи має об’єкт {tag} «{codes[1]}»? Почніть із «Так», якщо наявність "
            "випливає з наведеного, «Ні», якщо випливає відсутність, або «Невідомо», якщо жодне не випливає."
        )
        clauses = []
        for body, head in rules:
            conditions = " і ".join(phrase(value) for value in body)
            if held:
                clauses.append(f"Об’єкт {phrase(head)} щоразу, коли {conditions}.")
            else:
                clauses.append(f"Якщо об’єкт {conditions}, то він {phrase(head)}.")
    if layout:
        return "\n\n".join((title, "\n".join(f"- {line}" for line in clauses),
                            "\n".join(f"- {line}" for line in evidence), instructions))
    return "\n".join([title, " ".join(evidence), " ".join(clauses), instructions])


def worked(language, codes, answer, rounds, query):
    lines = [ANSWERS[language][answer]]
    if query is None:
        if language == "en":
            lines.append(f"Applying all rules until nothing else follows gives neither the presence "
                         f"nor the explicit absence of “{codes[1]}”.")
        else:
            lines.append(f"Навіть після застосування всіх правил до вичерпання нових висновків "
                         f"не випливає ані наявність, ані відсутність мітки «{codes[1]}».")
        return "\n".join(lines)

    def trace(value, visited):
        if value in visited or rounds[value][0] == 0:
            return []
        visited.add(value)
        parents = rounds[value][1]
        steps = []
        for parent in parents:
            steps.extend(trace(parent, visited))
        steps.append((parents, value))
        return steps

    for parents, value in trace(query, set()):
        if language == "en":
            body = " and ".join(f"the object {literal(language, p, codes)}" for p in parents)
            lines.append(f"Since {body}, the rule establishes that it {literal(language, value, codes)}.")
        else:
            body = " і ".join(f"об’єкт {literal(language, p, codes)}" for p in parents)
            lines.append(f"Оскільки {body}, за правилом об’єкт {literal(language, value, codes)}.")
    return "\n".join(lines)


def records(split, per_cell, seed):
    held = split == "held"
    for depth in DEPTHS:
        for domain in DOMAINS:
            for ordinal in range(per_cell):
                group = f"proof28-{split}-{domain}-{depth}-{ordinal:04}"
                rng = random.Random(stable_seed(seed, group))
                sources, guards, targets, base, inert, layout_order, count = make_world(rng, depth, held)
                alternate = base.copy()
                alternate[inert] = (base[inert][0], rng.choice((-1, 1)))
                codes = codebook(rng, count)
                renamed = codebook(rng, count)
                while set(codes.values()) & set(renamed.values()):
                    renamed = codebook(rng, count)
                name, new_name = ("".join(rng.choices(string.ascii_uppercase, k=5)) for _ in range(2))
                assert new_name != name
                fact_slot = rng.randrange(len(guards) + 1)
                for index, (source, target) in enumerate(zip(sources, targets)):
                    expected = 0 if target == 1 else 1 if target == -1 else 2
                    facts = guards.copy()
                    facts.insert(fact_slot, source)
                    variations = (
                        ("base", name, codes, base),
                        ("adjacency", name, codes, alternate),
                        ("rename", new_name, renamed, base),
                        ("layout", name, codes, [base[i] for i in layout_order]),
                    )
                    for variant, subject, names, rules in variations[:4 if held else 2]:
                        rounds, answer = audit(facts, rules, expected, depth)
                        query = None if answer == 2 else (1 if answer == 0 else -1)
                        in_prompt = facts[::-1] if variant == "layout" else facts
                        for language in LANGUAGES:
                            row = {
                                "id": f"{group}-{index}-{variant}-{language}",
                                "group_id": group,
                                "domain": domain,
                                "language": language,
                                "case": index,
                                "variant": variant,
                                "depth": depth,
                                "proof_depth": None if query is None else depth,
                                "answer": ANSWERS[language][answer],
                            }
                            prompt = render(language, domain, held, subject, names, in_prompt, rules, variant == "layout")
                            response = worked(language, names, answer, rounds, query)
                            yield row, prompt, response


def write_rows(output, filename, rows):
    raw = b"".join((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode() for row in rows)
    # Empty filename and zero timestamp make the gzip header deterministic.
    with (output / filename).open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as archive:
            archive.write(raw)
    return {
        "rows": len(rows),
        "sha256_uncompressed": hashlib.sha256(raw).hexdigest(),
        "sha256_gzip": hashlib.sha256((output / filename).read_bytes()).hexdigest(),
    }


def build(output, train_groups, held_groups, seed):
    output.mkdir(parents=True, exist_ok=True)
    counts, files, prompts = {}, {}, {}
    for split, size in (("train", train_groups), ("held", held_groups)):
        model_rows, keys = [], []
        normalized = set()
        for key, prompt, response in records(split, size, seed):
            fingerprint = " ".join(prompt.casefold().split())
            if fingerprint in normalized:
                raise ValueError(f"repeated prompt in {split}: {key['id']}")
            normalized.add(fingerprint)
            keys.append(key)
            if split == "train":
                model_rows.append({name: key[name] for name in ("id", "group_id", "domain", "language")}
                                  | {"prompt": prompt, "response": response})
            else:
                model_rows.append({"id": key["id"], "prompt": prompt})
        prompts[split] = normalized
        filename = "train.jsonl.gz" if split == "train" else "held-input.jsonl.gz"
        files[filename] = write_rows(output, filename, model_rows)
        if split == "held":
            files["held-key.jsonl.gz"] = write_rows(output, "held-key.jsonl.gz", keys)
        counts[split] = {
            "groups": len({row["group_id"] for row in keys}),
            "by_domain": dict(Counter(row["domain"] for row in keys)),
            "by_language": dict(Counter(row["language"] for row in keys)),
            "by_answer": dict(Counter(row["answer"] for row in keys)),
            "by_design_depth": dict(Counter(row["depth"] for row in keys)),
            "by_variant": dict(Counter(row["variant"] for row in keys)),
        }
    if prompts["train"] & prompts["held"]:
        raise ValueError("train and held prompts overlap")
    manifest = {
        "schema": "lab_train.bilingual_proof_panel.v1",
        "licence": "CC0-1.0",
        "provenance": "Original Lab-authored language and generated worlds; no source prompts or model outputs reused.",
        "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                          for name in ("build.py", "oracle.py")},
        "seed": seed,
        "groups_per_depth_domain": {"train": train_groups, "held": held_groups},
        "families": {"train": ["serial", "guarded_serial"], "held": ["alternative_gate", "split_merge"]},
        "counts": counts,
        "files": files,
    }
    (output / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                          encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20261228)
    parser.add_argument("--train-groups", type=int, default=64, help="Groups per domain/depth cell")
    parser.add_argument("--held-groups", type=int, default=12, help="Groups per domain/depth cell")
    args = parser.parse_args()
    if min(args.train_groups, args.held_groups) < 1:
        parser.error("group counts must be positive")
    build(args.out, args.train_groups, args.held_groups, args.seed)


if __name__ == "__main__":
    main()
