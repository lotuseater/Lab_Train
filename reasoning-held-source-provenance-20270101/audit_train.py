"""Count positive implication cycles from the immutable Stage A TRAIN files."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

PINS = {
    "432": ("0f027857ba29318b665790e04e54703e6dc26123",
            "reasoning-formal-expanded-20270101/data/train.jsonl.gz"),
    "474": ("c7a7ec2629909f5aa2164a2ee3222bc9f62f5dcc",
            "reasoning-formal-expanded-20270101/path-omission-retention-v1/addon.train.jsonl.gz"),
    "481": ("4337a41660163fbab338f4f07a25c0575fe8436d",
            "reasoning-cyclic-implications-20270101/data/train/formal.jsonl.gz"),
}
RULE = re.compile(r"r_if\(\s*([^,]+?)\s*,\s*([^()]+?)\s*\)")
FACT = re.compile(r"(r_fact|r_not)\(\s*([^,]+?)\s*,\s*([^()]+?)\s*\)")
QUERY = re.compile(r"q_logic\(\s*[^,]+\s*,\s*([^()]+?)\s*\)")


def load(repo, pin):
    rev, path = PINS[pin]
    blob = subprocess.check_output(["git", "-C", str(repo), "show", f"{rev}:{path}"])
    return blob, [json.loads(line) for line in gzip.decompress(blob).splitlines()]


def closure(edges, root):
    known = {root}
    while True:
        more = known | {b for a, b in edges if a in known}
        if more == known:
            return known
        known = more


def audit(repo):
    results = {}
    for pin in PINS:
        blob, rows = load(repo, pin)
        counts = Counter()
        labels = Counter()
        for row in rows:
            if row["subject"] != "logic":
                continue
            counts["logic"] += 1
            problem = row["formal"].partition("=>")[0]
            edges = set(RULE.findall(problem))
            cycle = {a for a, b in edges if a in closure(edges, b)}
            query = QUERY.search(problem)[1]
            counts["cycle_anywhere"] += bool(cycle)
            if query in cycle:
                counts["query_on_cycle"] += 1
                labels[row["answer"]] += 1
        rev, path = PINS[pin]
        results[pin] = dict(source_commit=rev, path=path, sha256=hashlib.sha256(blob).hexdigest(),
                            total=len(rows), logic=counts["logic"], cycle_anywhere=counts["cycle_anywhere"],
                            query_on_cycle=counts["query_on_cycle"], query_on_cycle_labels=dict(labels))
    _, rows = load(repo, "481")
    by_id = {row["id"]: row for row in rows}
    paired = Counter()
    for row in rows:
        if row["topology"] != "ring":
            continue
        twin = by_id[row["id"].replace("/ring/", "/cut/")]
        left, right = [r["formal"].partition("=>")[0] for r in (row, twin)]
        assert FACT.findall(left) == FACT.findall(right)
        assert QUERY.search(left)[0] == QUERY.search(right)[0]
        paired[f"{row['evidence']}_pairs"] += 1
        paired[f"{row['evidence']}_answer_flips"] += row["answer"] != twin["answer"]
    results["481_pairs"] = dict(paired)
    return results


if __name__ == "__main__":
    print(json.dumps(audit(Path(__file__).resolve().parents[1]), indent=2, sort_keys=True))
