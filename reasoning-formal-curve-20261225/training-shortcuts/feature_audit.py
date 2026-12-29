"""Measure label correlations with surface counts and signed forward closure."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import re

from audit import HERE, ROOT, load, pinned_train
from support import SCREEN_PIN, pinned_held

W72_PINS = {
    "train": "08b7d3d941cb771b9e1a95f3bc0301fc9f7da43d64af0defc520a92d8ccb4fbd",
    "held_all": "e333617afe950ae3cb540c1b1d1e463282cc0d33543a7aae75e34cbd762e6ca8",
}
THRESHOLD = 0.2
MIN_ROWS = 100
PRIMARY = ("statements", "rules", "asked_person_mentions", "query_concluding_rules", "rules_per_fact")
FEATURES = (*PRIMARY, "query_trait_mentions", "forward_closure_depth")


def logic_parts(row):
    asked = row["question"][1]
    rules, facts = [], []
    for slot, attrs in row["statements"]:
        if slot in {"r_fact", "r_not"}:
            facts.append((attrs["who"], attrs["trait"], slot == "r_fact"))
        else:
            premise = [attrs["trait"]]
            if slot == "r_and":
                premise.append(attrs["trait2"])
            rules.append((premise, attrs["trait3" if slot == "r_and" else "trait2"], slot != "r_ifnot"))
    return asked, facts, rules


def graph_depth(query, rules):
    by_goal = defaultdict(list)
    for premises, conclusion, _ in rules:
        by_goal[conclusion].append(premises)

    def visit(trait, path):
        return max((1 + max(visit(premise, path | {trait}) for premise in premises)
                    for premises in by_goal[trait] if not set(premises).intersection(path | {trait})), default=0)

    return visit(query, set())


def closure_depth(facts, rules, who):
    reached = {(trait, sign) for person, trait, sign in facts if person == who}
    depth = 0
    while True:
        added = {(end, sign) for premises, end, sign in rules
                 if all((trait, True) in reached for trait in premises)} - reached
        if not added:
            return depth
        depth += 1
        reached.update(added)


def feature_row(row):
    asked, facts, rules = logic_parts(row)
    body = row["prompt"].encode()[:row["statement_ends"][-1]].decode()
    words = lambda term: len(re.findall(rf"(?<!\w){re.escape(term)}(?!\w)", body, re.I))
    return dict(statements=len(row["statements"]), rules=len(rules),
                asked_person_mentions=words(asked["who"]), query_trait_mentions=words(asked["trait"]),
                query_concluding_rules=sum(end == asked["trait"] for _, end, _ in rules),
                rules_per_fact=len(rules) / len(facts) if facts else None,
                forward_closure_depth=closure_depth(facts, rules, asked["who"]))


def bucket_depth(row):
    if "depth" in row:
        return row["depth"]
    asked, _, rules = logic_parts(row)
    return graph_depth(asked["trait"], rules)


def pearson(xs, ys):
    n = len(xs)
    if n < 2 or len(set(xs)) == 1 or len(set(ys)) == 1:
        return None
    mean_x, mean_y = sum(xs) / n, sum(ys) / n
    dx = [x - mean_x for x in xs]
    dy = [y - mean_y for y in ys]
    return sum(a * b for a, b in zip(dx, dy, strict=True)) / math.sqrt(
        sum(x * x for x in dx) * sum(y * y for y in dy))


def correlate(rows):
    by_depth = defaultdict(list)
    for row in rows:
        by_depth[bucket_depth(row)].append((row["answer"], feature_row(row)))
    result = {}
    for depth, records in sorted(by_depth.items()):
        counts = Counter(label for label, _ in records)
        entry = dict(rows=len(records), label_counts=counts)
        if len(records) >= MIN_ROWS:
            correlations = {}
            for name, label in product(FEATURES, sorted(counts)):
                data = [(features[name], int(gold == label)) for gold, features in records
                        if features[name] is not None]
                r = pearson(*zip(*data)) if len(data) >= MIN_ROWS else None
                correlations.setdefault(name, {})[label] = dict(n=len(data), r=r)
            entry["pearson_one_vs_rest"] = correlations
        result[depth] = entry
    return result


def w72_rows(module, split):
    path = ROOT / "w72" / f"{split}.jsonl.gz"
    if module.sha(path) != W72_PINS[split]:
        raise ValueError(f"changed w72 source: {path}")
    return [row for row in module.read(path) if row["subject"] == "logic"]


def screened_rows(module):
    audit_path = HERE / "data/AUDIT.json"
    if sha256(audit_path.read_bytes()).hexdigest() != SCREEN_PIN:
        raise ValueError("#347 manifest changed")
    for name, entry in json.loads(audit_path.read_text())["files"].items():
        if name.startswith("logic-"):
            path = HERE / "data" / name
            if module.sha(path) != entry["sha256"]:
                raise ValueError(f"screened row source changed: {name}")
            yield from module.read(path)


def audit():
    module = load("w72-tollens")
    held = list(pinned_held(module))
    sources = {
        "w72/train": w72_rows(module, "train"),
        "w72/held_all": w72_rows(module, "held_all"),
        "tollens/train": pinned_train(module),
        "tollens/held-sign": [r for r in held if r["family"] != "path-broken"],
        "tollens/held-path": [r for r in held if r["family"] == "path-broken"],
        "tollens/screened-train": screened_rows(module),
    }
    results = {name: correlate(rows) for name, rows in sources.items()}
    large = []
    for source, strata in results.items():
        for depth, cell in strata.items():
            for feature, labels in cell.get("pearson_one_vs_rest", {}).items():
                for label, report in labels.items():
                    r = report["r"]
                    if r is not None and abs(r) >= THRESHOLD:
                        large.append(dict(source=source, depth=depth, feature=feature, label=label, **report))
    return dict(cells=results, threshold=THRESHOLD, min_rows=MIN_ROWS, threshold_hits=large)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE / "data/FEATURE-AUDIT.json")
    args = cli.parse_args()
    args.out.write_text(json.dumps(audit(), sort_keys=True, indent=2) + "\n")
