"""Audit the older bilingual lamp questions as printed in the December 20 selection."""
from collections import defaultdict
from fractions import Fraction as F
from graphlib import TopologicalSorter
from itertools import permutations, product
import math
import re

INTRO = ("fresh independent draw for that lamp. ", "якого стосується це правило. ")
STATE = re.compile(r"(\w+) (?:lamp|сигнал) (is not on|is off|is dark|is lit|is on|stays on|comes on|"
                   r"lights up|glows|світиться|увімкнений|не світиться|вимкнений)\b")
NEG = {"is not on", "is off", "is dark", "не світиться", "вимкнений"}


def parse(text):
    """Return parents, conditional sixteenths, query, polarity and observations."""
    body = text.split(INTRO[int(INTRO[1] in text)], 1)[1]
    graph, tables, tail = {}, defaultdict(dict), []
    for part in body.split(". "):
        literals = [(k, v not in NEG) for k, v in STATE.findall(part)]
        if not literals:
            continue
        numbers = re.findall(r"\d+", part.replace("в одному випадку з ", "1/"))
        if tail or len(numbers) != 2 or "?" in part:
            tail.extend(literals)
            continue
        name, on = literals.pop(0 if " whenever " in part else -1)
        parents = tuple(k for k, _ in literals)
        states = tuple(v for _, v in literals)
        a, d = map(int, numbers)
        if not (on and d in (8, 16) and 0 <= a <= d and len(set(parents)) == len(parents)
                and graph.setdefault(name, parents) == parents and states not in tables[name]):
            raise ValueError("invalid conditional table")
        tables[name][states] = a*(16//d)
    if not tail:
        raise ValueError("missing question")
    target, sign = tail.pop()
    seen = dict(tail)
    if (len(seen) != len(tail) or target in seen or not {target, *seen} <= graph.keys()
            or any(p not in graph for nodes in graph.values() for p in nodes)
            or any(len(tables[n]) != 2**len(graph[n]) for n in graph)):
        raise ValueError("invalid evidence, target or rule coverage")
    return graph, tables, target, sign, seen


def solve(spec):
    """Return exact P(query), retaining only ancestors needed for the two masses."""
    graph, tables, target, sign, seen = spec
    order = tuple(TopologicalSorter(graph).static_order())
    keep = {target, *seen}
    for node in reversed(order):
        if node in keep:
            keep.update(graph[node])
    nodes = tuple(n for n in order if n in keep)
    hidden = [n for n in nodes if n not in seen and n != target]
    weights = []
    for value in (sign, not sign):
        mass = 0
        for bits in product((True, False), repeat=len(hidden)):
            state = {**seen, **dict(zip(hidden, bits)), target:value}
            w = 1
            for node in nodes:
                rate = tables[node][tuple(state[p] for p in graph[node])]
                w *= rate if state[node] else 16-rate
            mass += w
        weights.append(mass)
    if not sum(weights):
        raise ValueError("impossible observation")
    return F(weights[0], sum(weights)), nodes, weights


def key(spec, nodes):
    """Same canonical numbering as #130. Both target polarities require the same two masses."""
    graph, tables, target, _, seen = spec
    if any(a % 2 for n in nodes for a in tables[n].values()):
        return None  # The reference writer uses integer eighths throughout.
    def encode(names):
        result = []
        for n in names:
            indices = tuple(names.index(p) for p in graph[n])
            axes = tuple(sorted(indices))
            rates = []
            for signs in product((True, False), repeat=len(axes)):
                assignment = dict(zip(axes, signs))
                rates.append(tables[n][tuple(assignment[i] for i in indices)] // 2)
            evidence = ("lit" if seen[n] else "dark") if n in seen else "?"
            result.append((evidence, axes, tuple(rates)))
        return tuple(result)
    return min(encode((target,)+rest) for rest in permutations(set(nodes)-{target}))


def response(p, prompt, uk):
    tail = prompt.split(INTRO[int(uk)])[-1]
    if "odds" in tail or "логарифм" in tail:
        return f"{math.log(p/(1-p)):.3f}", "log"
    if re.search(r"digit|округли до найближчого|парне", tail):
        return str(round(8*p)), "round"
    if "proved" in tail or "доведено" in tail:
        options = ("спростовано","доведено","невідомо") if uk else ("disproved","proved","unknown")
        return options[0 if p == 0 else 1 if p == 1 else 2], "verdict"
    if "fraction" not in tail and "дробом" not in tail:
        raise ValueError("unknown answer convention")
    return f"{p.numerator}/{p.denominator}", "fraction"


def recodings(held):
    """Close the held-out graphs under consistently reversing a binary state.

    Reversing a node complements its rates, flips its observation and swaps
    the corresponding input axis of every child, including hidden children.
    """
    out = set()
    for graph in held:
        d = len(graph)
        for flips in product((False, True), repeat=d):
            tables, parents, evidence = {}, {}, {}
            for i, (obs, axes, rates) in enumerate(graph):
                parents[i] = axes
                if obs != "?":
                    evidence[i] = (obs == "lit") ^ flips[i]
                tables[i] = {tuple(s ^ flips[j] for s,j in zip(bits, axes)):
                             2*(8-r if flips[i] else r)
                             for bits, r in zip(product((True, False), repeat=len(axes)), rates, strict=True)}
            spec = parents, tables, 0, True, evidence
            out.add(key(spec, tuple(range(d))))
    return out
