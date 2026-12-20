"""Check the 1216 lights writer from rendered rules and exact joint weights."""
import re
from fractions import Fraction
from graphlib import TopologicalSorter
from itertools import permutations, product
from math import prod

WRITER = "program:bayes-worked-prefix-1216-v1"
STATES = ("lit", "dark")
LIGHT = r"(?:Amber|Blue|Coral|Green|Ivory|Violet)"


def match(pattern, text):
    m = re.fullmatch(pattern, text)
    if not m:
        raise ValueError(f"Unexpected lights clause: {text!r}")
    return m.groups()


def conditions(text):
    terms = {}
    for item in text.split(" and ") if text else ():
        name, state = match(rf"({LIGHT}) is (lit|dark)", item)
        if name in terms:
            raise ValueError("Repeated condition")
        terms[name] = state
    return terms


def parse(prompt):
    # Check the mathematical problem, independent of the trailing output instructions.
    body = prompt.splitlines()[0].split(". ")
    if body[1:2] != ["Each light is drawn independently given the lights named in its rule"]:
        raise ValueError("Missing independence assumption")
    target, = match(rf"What (?:is the chance|probability would you give) that ({LIGHT}) is lit\?", body.pop())
    prefix = "The report says "
    evidence = conditions(body.pop()[len(prefix):]) if body[-1].startswith(prefix) else {}
    graph, tables = {}, {}
    for clause in body[2:]:
        given, name, rate = match(rf"(?:When (.+), )?({LIGHT}) lights in ([0-8]) of 8 cases", clause)
        cond = conditions(given)
        if graph.setdefault(name, tuple(cond)) != tuple(cond):
            raise ValueError("Inconsistent parents")
        table = tables.setdefault(name, {})
        key = tuple(cond.values())
        if key in table:
            raise ValueError("Repeated conditional probability")
        table[key] = int(rate)
    if target not in graph or target in evidence or evidence.keys() - graph.keys():
        raise ValueError("Invalid query or report")
    order = tuple(TopologicalSorter(graph).static_order())
    if any(n not in graph or len(tables[n]) != 2 ** len(graph[n]) for n in order):
        raise ValueError("Incomplete probability table")
    keep = {target, *evidence}
    for name in reversed(order):
        if name in keep:
            keep.update(graph[name])
    return graph, tables, target, evidence, keep


def core_key(prompt):
    """Canonicalize this writer's ancestral graph under renaming, preserving the query, CPTs and evidence."""
    graph, tables, target, evidence, keep = parse(prompt)

    def encode(names):
        # Reorder each CPT to put its parent axes in canonical index order.
        nodes = []
        for name in names:
            indices = tuple(names.index(n) for n in graph[name])
            parents = tuple(sorted(indices))
            rates = []
            for values in product(STATES, repeat=len(parents)):
                states = dict(zip(parents, values))
                rates.append(tables[name][tuple(states[i] for i in indices)])
            nodes.append((evidence.get(name, "?"), parents, tuple(rates)))
        return tuple(nodes)

    return min(encode((target,) + rest) for rest in permutations(keep - {target}))


def verify(row):
    """Raise ValueError for an invalid rule, derivation, posterior or rounded label."""
    graph, tables, target, evidence, keep = parse(row["prompt"])

    def factor(name, world):
        rate = tables[name][tuple(world[n] for n in graph[name])]
        return rate if world[name] == "lit" else 8 - rate

    # Enumerate *all* lights, including those left out of the worked solution.
    mass = dict.fromkeys(STATES, 0)
    for states in product(STATES, repeat=len(graph)):
        world = dict(zip(graph, states))
        if evidence.items() <= world.items():
            mass[world[target]] += prod(factor(n, world) for n in graph)
    if not sum(mass.values()):
        raise ValueError("Impossible evidence")
    p = Fraction(mass["lit"], sum(mass.values()))

    # The written expansion sums only over ancestors. Permit arbitrary factor order.
    answer = row["answer"]
    names = re.findall(rf"({LIGHT})=", answer.partition("\n")[0])
    if set(names) != keep or len(names) != len(keep):
        raise ValueError("Wrong variables in worked solution")
    hidden = sorted(keep - {target} - evidence.keys())
    lines, totals = [], []
    for state in STATES:
        terms = []
        for values in product(STATES, repeat=len(hidden)):
            world = {**evidence, target: state, **dict(zip(hidden, values))}
            weights = [factor(n, world) for n in names]
            terms.append(prod(weights))
            factors = " ".join(f"{n}={world[n]}:{w}" for n, w in zip(names, weights))
            lines.append(f"{state} {factors} = {'*'.join(map(str, weights))} = {terms[-1]}")
        total = sum(terms)
        if total * 8 ** (len(graph) - len(keep)) != mass[state]:
            raise ValueError("Joint mass mismatch")
        totals.append(total)
        subtotal = "+".join(map(str, terms)) + " = " if len(terms) > 1 else ""
        lines.append(f"Σ{state} = {subtotal}{total}")
    a, b = totals
    lines.append(f"P = {a}/({a}+{b}) = {p.numerator}/{p.denominator}")
    scaled = 8 * p
    q, r = divmod(scaled.numerator, scaled.denominator)
    up = 2 * r >= scaled.denominator
    proof = f"8P = {scaled}"
    if r:
        proof += f" = {q}+{r}/{scaled.denominator}, 2*{r}{'>=' if up else '<'}{scaled.denominator}"
    lines.extend([proof, str(q + up)])
    if answer.splitlines() != lines:
        raise ValueError(f"Incorrect worked answer for {row.get('id')}")
    return p
