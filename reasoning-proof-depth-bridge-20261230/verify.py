"""Independently reconstruct bilingual clauses and verify signed exact proof depth."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

CODE = r"[A-Z]{2}[0-9]{3}"
RULE = {
    ("en", "train"): rf"A person with (.+) is recorded as (lacking|having) ({CODE})\.",
    ("en", "held"): rf"Record (absence of|membership in) ({CODE}) for anyone listed under (.+)\.",
    ("uk", "train"): rf"Якщо людина має (.+), то в неї (немає|є) ({CODE})\.",
    ("uk", "held"): rf"Позначте (відсутність|наявність) ({CODE}) для кожного, кого внесено до (.+)\.",
}
FACT = {"en": rf"({CODE}) has code ({CODE})\.", "uk": rf"У картці ({CODE}) є код ({CODE})\."}
QUESTION = {
    "en": rf"Does ({CODE}) have code ({CODE})\? Answer true, false, or unknown\.",
    "uk": rf"Чи є код ({CODE}) у картці ({CODE})\? Відповідайте true, false або unknown\.",
}
NEG = {"lacking", "absence of", "немає", "відсутність"}


def parse(prompt, language, split):
    _, *lines, question = prompt.splitlines()
    person, query = re.fullmatch(QUESTION[language], question).groups()
    if language == "uk":
        person, query = query, person
    facts, rules = set(), []
    for line in lines:
        fact = re.fullmatch(FACT[language], line)
        if fact:
            owner, trait = fact.groups()
            if owner == person:
                facts.add(trait)
        else:
            groups = re.fullmatch(RULE[language, split], line).groups()
            ant, sign, head = groups if split == "train" else (groups[2], groups[0], groups[1])
            conditions = tuple(re.findall(CODE, ant))
            assert ant == (" and " if language == "en" else " і ").join(conditions)
            rules.append((conditions, head, sign in NEG))
    return facts, rules, query


def depth(facts, rules, query, first_only=False):
    reached = {(x, False) for x in facts}
    step = 0
    while True:
        if (query, False) in reached:
            return "true", step
        if (query, True) in reached:
            return "false", step
        extended = reached | {
            (head, neg) for ant, head, neg in rules
            if all((x, False) in reached for x in (ant[:1] if first_only else ant))
        }
        if extended == reached:
            return "unknown", None
        reached = extended
        step += 1


def satisfiable(clauses):
    """Boolean CNF check with splitting and unit propagation."""
    while clauses:
        if any(not c for c in clauses):
            return False
        unit = next((c[0] for c in clauses if len(c) == 1), None)
        if unit is None:
            chosen = min(clauses, key=len)[0]
            # Try false first to avoid exploring disconnected positive chains.
            return any(satisfiable([*clauses, (literal,)]) for literal in (-abs(chosen), abs(chosen)))
        clauses = [tuple(x for x in c if x != -unit) for c in clauses if unit not in c]
    return True


def cnf(facts, rules, query):
    vocab = sorted({query} | facts | {head for _, head, _ in rules} |
                   {a for ant, _, _ in rules for a in ant})
    ids = {node: i for i, node in enumerate(vocab, 1)}
    clauses = [(ids[f],) for f in facts]
    clauses += [tuple([-ids[a] for a in ant] + [ids[head] * (-1 if neg else 1)])
                for ant, head, neg in rules]
    q = ids[query]
    pos, neg = satisfiable([*clauses, (q,)]), satisfiable([*clauses, (-q,)])
    assert pos or neg, "inconsistent evidence"
    return "unknown" if pos and neg else "true" if pos else "false"


def rooted_shape(rules, query):
    parents = {head: ant for ant, head, _ in rules}
    assert len(parents) == len(rules)
    def shape(trait):
        return "(" + "".join(sorted(shape(p) for p in parents[trait])) + ")" if trait in parents else "L"
    return shape(query)


def verify(folder):
    manifest = json.loads((folder / "MANIFEST.json").read_bytes())
    def load(stem):
        name = f"{stem}.jsonl.gz"
        payload = (folder / name).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == manifest["files"][name]["sha256"]
        rows = list(map(json.loads, gzip.decompress(payload).splitlines()))
        assert len(rows) == manifest["files"][name]["rows"] == len({r["id"] for r in rows})
        return rows
    inputs = {r["id"]: r["prompt"] for r in load("held-input")}
    prior_shapes, prior_prompts, result = set(), set(), {}
    for split in ("train", "held"):
        rows = load("train" if split == "train" else "held-key")
        if split == "held":
            assert inputs.keys() == {r["id"] for r in rows}
        by_group, by_cell, unary = defaultdict(list), Counter(), defaultdict(list)
        for row in rows:
            prompt = row.get("prompt", inputs.get(row["id"]))
            assert prompt not in prior_prompts
            prior_prompts.add(prompt)
            facts, rules, query = parse(prompt, row["language"], split)
            label, rounds = depth(facts, rules, query)
            assert label == row["response"] == cnf(facts, rules, query), row["id"]
            assert rounds == (row["depth_cell"] if row["intact"] else None)
            shape = rooted_shape(rules, query)
            assert shape not in prior_shapes
            by_group[row["group_id"]].append((shape, rules, query, row["language"], Counter(prompt.split())))
            by_cell[f'{row["depth_cell"]}/{row["language"]}/{label}'] += 1
            unary[row["group_id"], row["language"]].append(depth(facts, rules, query, True)[0] == label)
        shapes = set()
        for variants in by_group.values():
            assert len(variants) == 4
            s = variants[0][0]
            assert all(v[:3] == variants[0][:3] for v in variants)
            assert all(a[4] == b[4] for a in variants for b in variants if a[3] == b[3])
            assert s not in shapes
            shapes.add(s)
        prior_shapes.update(shapes)
        result[split] = {"rows": len(rows), "worlds": len(by_group), "cells": by_cell,
                         "unary_correct": sum(sum(v) for v in unary.values()),
                         "unary_complete_pairs": sum(all(v) for v in unary.values())}
    return result


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    print(json.dumps(verify(root / "data"), indent=2, sort_keys=True))
