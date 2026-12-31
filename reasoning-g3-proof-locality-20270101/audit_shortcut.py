"""Audit typed statements, not answer-bearing formal text or contrast metadata."""
import json, sys
from collections import Counter, defaultdict

def signature(row):
    who = row["question"][1]["who"]
    goal = row["question"][1]["trait"]
    facts = defaultdict(set)
    rules = []
    for op, fields in row["statements"]:
        if op == "r_fact":
            facts[fields["who"]].add(fields["trait"])
        else:
            rules.append((op, fields["trait"], fields["trait2"]))
    others = set().union(*(v for p,v in facts.items() if p != who))
    # One rule hop from a queried root; no traversal of proof chains.
    # Use the global pattern of shared roots and direct successor incidence.
    roots = facts[who]
    return (len(roots & others),
            tuple(sorted((op, b in others, b == goal)
                         for op,a,b in rules if a in roots)),
            tuple(sorted((op, a in others) for op,a,b in rules if b == goal)))

def audit(path):
    groups = defaultdict(Counter)
    labels = Counter()
    ids = set()
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        assert r["id"] not in ids
        ids.add(r["id"])
        labels[r["answer"]] += 1
        groups[signature(r)][r["answer"]] += 1
    n = len(ids)
    assert n == 6144 and set(labels.values()) == {2048}
    print(json.dumps({"rows":n,"labels":labels,"signature_classes":len(groups),
        "retrospective_majority_correct":sum(max(c.values()) for c in groups.values()),
        "note":"In-sample signature oracle, not held-out model accuracy."}, indent=2))
if __name__ == "__main__":
    audit(sys.argv[1])
