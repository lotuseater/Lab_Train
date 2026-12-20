"""Reproduce historical shortcut probes and compare four pinned exports with both new banks."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re

from build import HERE, pretty, receipt, supplement
from worked import load, normalize, require, select


def crossed_logic(text):
    """Use the endpoint signs and a local implication, ignoring the deletion and interior."""
    root = text[0]
    goal = re.search(r"(?:states? of|стани) ([A-Z]) ", text)[1]
    relations, implications = [], []
    clauses = re.split(r" (?:\d+)\. ", re.split("List |Перелічіть", text)[0])[1:]
    for clause in clauses:
        a, b = re.findall(r"\b[A-L]\b", clause)
        if "If " in clause or "Якщо " in clause:
            implications.append((a, b))
        else:
            relations.append((a, b, int("opposite" in clause or "протилежні" in clause)))
    bit = next(sign for x, _, sign in relations if x == root)
    tip, flip = next((x, sign) for x, y, sign in relations if y == goal)
    fixed = any(tip == edge[bit] for edge in implications)
    initial = [bit ^ flip]
    return dict(before=initial, after=initial if fixed else [0, 1])


def crossed_probability(text):
    """A generator-specific shortcut: ignore both route definitions and the fresh rates."""
    rates = re.split(r"Defect prior: |Початкова ймовірність дефекту: ", text)[1]
    p, s, f = map(int, re.findall(r"(\d+)/10", rates)[:3])
    positive = re.search(r"(?:Day: |День: )A\+ → ([MN])", text)[1]
    copy = (positive == "M") == (s in (6, 7))
    u, v = 5 + (p-1) % 3, 1 + int(p in (4, 5, 6, 8))
    a, b = Fraction(s * (10 if copy else u), 100), Fraction(f * (10 if copy else v), 100)
    return dict(joint_defect=str(a), joint_no_defect=str(b), posterior=str(p*a / (p*a + (10-p)*b)))


def probe(row, counts):
    text, exact, family = row["problem"], row["answer_exact"], row["family"]
    if family == "inert-adjacency-vs-alternate-path":
        counts["logic_full"] += 1
        counts["logic_shortcut_exact"] += crossed_logic(text) == exact
    elif family == "conditional-report-provenance":
        counts["probability_full"] += 1
        counts["probability_shortcut_exact"] += crossed_probability(text) == exact
    elif row.get("query") == "posterior":
        prior = int(row["group_id"].split("-")[-3])
        counts["posterior"] += 1
        counts["posterior_above_prior"] += Fraction(exact) > Fraction(prior, 10)


def compare(legacy, crossed):
    old = HERE.parent / "reasoning-structural-candidate-20261218"
    v1 = json.loads((old / "MANIFEST.json").read_bytes())["exports"]
    v2 = json.loads((old / "crossed-controls" / "EXPANSION.json").read_bytes())
    source, _ = load()
    checked, _, _ = select(source)
    protected = {normalize(r["prompt"]) for r in source + checked}
    extra = set()
    bank, _, _ = supplement(protected)
    extra.update(normalize(r["prompt"]) for r in bank)
    result = {}
    for path, expected in [
        (legacy / "train_candidate.jsonl", v1["train_candidate"]),
        (legacy / "public_dev.jsonl", v1["public_dev"]),
        (crossed / "train.jsonl", dict(rows=6144, sha256=v2["combined_train_sha256"])),
        (crossed / "public-dev.jsonl", dict(rows=512, sha256=v2["public_dev_sha256"]))]:
        raw = path.read_bytes()
        require(receipt(raw) == expected, f"unexpected historical export {path}")
        counts = Counter()
        for row in map(json.loads, raw.splitlines()):
            prompt = normalize(row["problem"])
            counts["matches_original_or_clean"] += prompt in protected
            counts["matches_supplement"] += prompt in extra
            probe(row, counts)
        result[path.name] = {**expected, **counts}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("legacy", type=Path)
    cli.add_argument("crossed", type=Path)
    args = cli.parse_args()
    print(pretty(compare(args.legacy, args.crossed)), end="")
