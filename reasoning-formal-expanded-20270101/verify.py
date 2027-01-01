"""Independent arithmetic, Bayesian-tree and signed Horn answer checks."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import chain
import json

from build import HOME, digest, records, task, unpack


def satisfiable(clauses):
    # Unit refutation decides Horn CNF, with the query literal as an extra unit.
    fixed = {clause[0] for clause in clauses if len(clause) == 1}
    while True:
        if any(-literal in fixed for literal in fixed):
            return False
        expanded = set(fixed)
        for clause in clauses:
            if any(lit in fixed for lit in clause):
                continue
            live = [lit for lit in clause if -lit not in fixed]
            if not live:
                return False
            if len(live) == 1:
                expanded.add(live[0])
        if fixed == expanded:
            return True
        fixed = expanded


def logic(statements, fields):
    person, goal = fields
    names = {goal}
    for op, args in statements:
        names.update(args[1:] if op in ("r_fact", "r_not") else args)
    integer = {name: i for i, name in enumerate(sorted(names), 1)}
    clauses = []
    for op, args in statements:
        if op in ("r_fact", "r_not"):
            if args[0] == person:
                clauses.append((integer[args[1]] * (1 if op == "r_fact" else -1),))
        else:
            clauses.append(tuple(chain((-integer[name] for name in args[:-1]),
                                       (integer[args[-1]] * (-1 if op == "r_ifnot" else 1),))))
    positive = satisfiable([*clauses, (integer[goal],)])
    negative = satisfiable([*clauses, (-integer[goal],)])
    assert positive or negative
    return "unknown" if positive and negative else "true" if positive else "false"


def counts(statements, fields):
    inventory = {}
    for op, args in statements:
        who, amount = args[0], int(args[2 if op == "c_give" else 1])
        if op == "c_start":
            inventory[who] = amount
        elif op == "c_give":
            inventory[who] -= amount
            inventory[args[1]] += amount
        else:
            inventory[who] += amount if op == "c_find" else -amount
        assert inventory[who] >= 0
    return str(inventory[fields[0]])


def chance(statements, fields):
    on = next(args[1] for op, args in statements if op == "ch_base")
    parents, prior, factors, seen = {}, {}, defaultdict(dict), {}
    children = defaultdict(set)
    for op, args in statements:
        if op == "ch_base":
            prior[args[0]] = int(args[-1])
        elif op == "ch_seen":
            seen[args[0]] = args[1] == on
        else:
            parent, state, child, child_state, value = args
            assert child_state == on
            parents[child] = parent
            factors[child][state == on] = int(value)
            children[parent].add(child)
    query, state = fields
    asked = state == on

    def mass(constraints):
        @lru_cache(None)
        def likelihood(node, parent_value):
            p = factors[node][parent_value] if node in parents else prior[node]
            weight = 0
            for value, local in ((False, 10-p), (True, p)):
                if node in constraints and constraints[node] != value:
                    continue
                for child in children[node]:
                    local *= likelihood(child, value)
                weight += local
            return weight
        product = 1
        for root in prior:
            product *= likelihood(root, None)
        return product

    denominator = mass(seen)
    assert denominator > 0
    numerator = 0 if query in seen and seen[query] != asked else mass({**seen, query: asked})
    decile = (20*numerator + denominator) // (2*denominator)
    return f"{10*decile} percent"


def main():
    data = HOME / "data"
    pin = json.loads((data / "MANIFEST.json").read_bytes())
    blob = (data / "train.jsonl.gz").read_bytes()
    assert digest(blob) == pin["train"]["sha256"]
    solvers = {"logic": logic, "ahead": chance, "counts": counts}
    observed, scores = set(), Counter()
    for row in unpack(blob):
        assert row["split"] == "train" and "prompt" not in row
        identifier = task(row)
        assert identifier not in observed
        observed.add(identifier)
        statements, (_, query), _ = records(row["formal"])
        subject = row["subject"]
        actual = solvers[subject](statements, query)
        assert actual == row["answer"], (row, actual)
        scores[subject] += 1
    assert dict(scores) == pin["train"]["subjects"]
    for filename, evaluation in pin["evaluation"].items():
        assert digest((data / filename).read_bytes()) == evaluation["sha256"]
    print(json.dumps(dict(rows=len(observed), subjects=scores, wrong=0), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
