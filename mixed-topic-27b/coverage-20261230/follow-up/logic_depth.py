"""Audit minimum synchronous forward depth on the w72-longmix typed wire."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path


def query_depth(row):
    _, query = row["question"]
    reached, rules = set(), []
    for slot, entry in row["statements"]:
        a = entry["trait"]
        if slot in ("r_fact", "r_not"):
            if entry["who"] == query["who"]:
                reached.add((a, slot == "r_fact"))
        elif slot in ("r_if", "r_ifnot"):
            rules.append(({(a, True)}, (entry["trait2"], slot == "r_if")))
        elif slot == "r_and":
            rules.append(({(a, True), (entry["trait2"], True)}, (entry["trait3"], True)))
        else:
            raise ValueError(f"unknown logic slot {slot}")
    depth = 0
    target = query["trait"]
    first = {}
    while True:
        for polarity in (True, False):
            if (target, polarity) in reached:
                first.setdefault(polarity, depth)
        new = {out for antecedents, out in rules if antecedents <= reached} - reached
        if not new:
            break
        reached |= new
        depth += 1
    if len(first) > 1:
        raise ValueError("dual derivation for asked literal")
    label = "true" if True in first else "false" if False in first else "unknown"
    if label != row["answer"]:
        raise ValueError(f"formal label mismatch at {row['index']}")
    return label, str(next(iter(first.values()), "none")), depth


def audit(path):
    payload = path.read_bytes()
    plain = gzip.decompress(payload) if path.suffix == ".gz" else payload
    subjects, counts, lengths, saturated = Counter(), Counter(), Counter(), Counter()
    identities, typed = set(), set()
    for line in plain.splitlines():
        row = json.loads(line)
        task = row["question"][0]
        subjects[task] += 1
        if task != "q_logic":
            continue
        label, first, closure = query_depth(row)
        counts[f"{label}/{first}"] += 1
        lengths[str(len(row["statements"]))] += 1
        saturated[f"{label}/{closure}"] += 1
        # Literal names and rule order are retained. This is an exact wire audit.
        typed.add(json.dumps([sorted(json.dumps(s, sort_keys=True) for s in row["statements"]),
                              row["question"]], sort_keys=True))
        identities.add(row["prompt"])
    return {"sha256": hashlib.sha256(payload).hexdigest(), "subjects": subjects,
            "minimum_proof_depth": counts, "saturation_depth": saturated, "statements": lengths,
            "unique_wire": len(typed), "unique_prompts": len(identities)}, typed


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("train", type=Path)
    cli.add_argument("replacement_subset", type=Path)
    cli.add_argument("held", type=Path)
    args = cli.parse_args()
    train, t = audit(args.train)
    replacement, r = audit(args.replacement_subset)
    held, h = audit(args.held)
    if r - t or t & h:
        raise ValueError("wrong replacement lineage or exact held overlap")
    result = {"train": train, "replacement_subset_of_train": replacement,
              "held_long2": held, "exact_logic_wire_overlap": len(t & h)}
    print(json.dumps(result, indent=2, sort_keys=True))
