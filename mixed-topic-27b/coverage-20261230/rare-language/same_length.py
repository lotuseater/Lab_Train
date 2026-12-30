"""Tighten #390 prompt-token matching while preserving exact answer dose."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from match import digest


def order(row):
    return hashlib.sha256(f"rare-same-length/{row['id']}".encode()).digest()


def key(row):
    return row["lang"], row["prompt"], row["answer"]


def reselect(layout, excluded, original):
    rare_groups = {s["treatment"]["group"] for s in original["slots"]}
    pool = defaultdict(list)
    for row in sorted(layout, key=order):
        if (
            row["id"] not in excluded and row["group"] not in rare_groups
            and row["topic"] in ("analysis", "planning", "recall", "english-evidence", "ukrainian")
            and row.get("answer") and row["answer"] == row["full_answer"]
            and row["prompt"] == row["full_prompt"]
        ):
            pool[key(row)].append(row)
    options = {}
    for i, old in enumerate(original["slots"]):
        by_group = {}
        for row in pool[key(old["treatment"])]:
            by_group.setdefault(row["group"], row)
        options[i] = by_group
    owner = {}

    def augment(slot, seen):
        for group in options[slot]:
            if group in seen:
                continue
            seen.add(group)
            if group not in owner or augment(owner[group], seen):
                owner[group] = slot
                return True
        return False

    for i in sorted(options, key=lambda i: len(options[i])):
        augment(i, set())
    assigned = {slot: options[slot][group] for group, slot in owner.items()}
    return assigned

def fill(layout, excluded, original, assigned):
    used = {s["treatment"]["group"] for s in original["slots"]} | {r["group"] for r in assigned.values()}
    options = defaultdict(list)
    for r in layout:
        if (r["id"] not in excluded and r["group"] not in used and r.get("answer")
                and r["answer"] == r["full_answer"] and r["prompt"] == r["full_prompt"]
                and r["topic"] in ("analysis", "planning", "recall", "english-evidence", "ukrainian")):
            options[r["lang"], r["answer"]].append(r)
    for slot, old in enumerate(original["slots"]):
        if slot in assigned:
            continue
        treatment = old["treatment"]
        pool = options[treatment["lang"], treatment["answer"]]
        control = min((r for r in pool if r["group"] not in used),
                      key=lambda r: (abs(r["prompt"] - treatment["prompt"]), order(r)))
        used.add(control["group"])
        assigned[slot] = control
    return [dict(old, control=assigned[i]) for i, old in enumerate(original["slots"])]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("layout", type=Path)
    cli.add_argument("exclusions", type=Path)
    cli.add_argument("--original", type=Path, default=Path(__file__).resolve().parent / "data" / "MATCHED.json")
    args = cli.parse_args()
    original = json.loads(args.original.read_bytes())
    assert digest(args.layout) == original["layout_sha256"]
    assert digest(args.exclusions) == original["exclusions_sha256"]
    excluded = {json.loads(line)["id"] for line in args.exclusions.read_bytes().splitlines()}
    with args.layout.open() as stream:
        layout = list(map(json.loads, stream))
    fixed = reselect(layout, excluded, original)
    exact = {
        lang: [i for i in sorted(fixed) if fixed[i]["lang"] == lang]
        for lang in ("en", "uk")
    }
    balanced = min(map(len, exact.values()))
    pairs = fill(layout, excluded, original, fixed.copy())
    assert len({r[arm]["group"] for r in pairs for arm in ("control", "treatment")}) == 80
    assert all(r["control"]["lang"] == r["treatment"]["lang"] and
               r["control"]["answer"] == r["treatment"]["answer"] for r in pairs)
    diffs = [r["control"]["prompt"] - r["treatment"]["prompt"] for r in pairs]
    report = {k: original[k] for k in ("source", "cap", "tokenizer_sha256",
                                       "layout_sha256", "exclusions_sha256")}
    report.update(exact_prompt_pairs=len(fixed),
                  exact_balanced_subset=sorted(exact["en"][:balanced] + exact["uk"][:balanced]),
                  slots=pairs,
                  answer_tokens_each=sum(p["treatment"]["answer"] for p in pairs),
                  prompt_tokens={arm: sum(p[arm]["prompt"] for p in pairs) for arm in ("control", "treatment")},
                  absolute_prompt_token_delta=sum(map(abs, diffs)))
    print(json.dumps(report, indent=2, sort_keys=True))
