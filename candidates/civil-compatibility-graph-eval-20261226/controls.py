"""Artificial oracle-metadata/constraint controls, not LLM predictions."""
from collections import Counter
from itertools import product
from build import *
from graphs import feasible,decode
from score import score
NAMES=("gold","ignore_graph_change","ignore_relation_23","cartesian_marginals","choose_one","ignore_verified_updates","variant_table")
def table():
    # Dev-only majority exact solution set in canonical numbered slots.
    # Receives variant metadata at test, not text; ignores graph.
    votes={v:Counter() for v in VARIANTS}
    for s in cases():
        if s["split"]!="dev":continue
        for g,v in product(range(2),VARIANTS):
            votes[v][feasible(decode(s["graphs"][g]),s["sizes"],binding(s,v))]+=1
    return {v:min(c,key=lambda k:(-c[k],k)) for v,c in votes.items()}
def predictions(rs,rule):
    lookup={s["id"]:s for s in cases()};t=table()
    out={}
    for r in rs:
        s=lookup[r["group"]];g=r["graph"];v=r["variant"];p=solutions(s,g,v)
        if rule=="ignore_graph_change":p=solutions(s,0,v)
        elif rule=="ignore_verified_updates":p=solutions(s,g,"base")
        elif rule=="ignore_relation_23":
            graph=list(decode(s["graphs"][g]));graph[2]=frozenset(product(range(s["sizes"][1]),range(s["sizes"][2])))
            p=tuple(tuple(s["codes"][i] for i in x) for x in feasible(tuple(graph),s["sizes"],binding(s,v)))
        elif rule=="cartesian_marginals":
            if p:p=tuple(product(*(sorted({x[i] for x in p}) for i in range(3))))
        elif rule=="choose_one":p=p[:1]
        elif rule=="variant_table":p=tuple(tuple(s["codes"][i] for i in x) for x in t[v])
        elif rule!="gold":raise ValueError(rule)
        out[r["id"]]=answer(p,s["fixed"],r["task"])
    return out
def controls(rs):return {n:score(rs,predictions(rs,n)) for n in NAMES}
