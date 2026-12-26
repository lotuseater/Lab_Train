"""Artificial controls with oracle context or metadata, not learned LLM output."""
from collections import Counter
import re
from build import *
from graph import paths
from score import score
NAMES=("gold","global_reverse","ignore_anchor","ignore_graph_edit","choose_one","canonical_slot_table","display_order","ignore_rename","query_reverse_only","first_mention_anchor")
def slot_table():
    # Dev-only mode of full anchor and path-set represented by positions in
    # the displayed inventory. Test uses no graph and no source anchor.
    c=Counter()
    for s in cases():
        if s["split"]!="dev":continue
        inv={v:i for i,v in enumerate(s["display"])}
        for g in range(2):
            a=tuple(inv[i] for i in s["anchor"])
            ps=tuple(sorted(tuple(inv[i] for i in p) for p in solutions(s,g)))
            c[a,ps]+=1
    return min(c,key=lambda k:(-c[k],k))
def predictions(rs,rule):
    lookup={s["id"]:s for s in cases()};table=slot_table();out={}
    for r in rs:
        s=lookup[r["group"]];g=r["graph"];a=tuple(s["anchor"]);q=tuple(s["query"]);ps=solutions(s,g);nm=names(s,r["renamed"]);t=r["task"]
        if rule=="global_reverse":a=a[::-1];ps=tuple(p[::-1] for p in ps)
        elif rule=="ignore_anchor":ps=paths(graph(s,g),s["n"])
        elif rule=="ignore_graph_edit":ps=solutions(s,0)
        elif rule=="choose_one":ps=ps[:1]
        elif rule=="display_order":ps=(tuple(s["display"]),);a=ps[0][:2]
        elif rule=="ignore_rename":nm=names(s,0)
        elif rule=="query_reverse_only":q=q[::-1]
        elif rule=="canonical_slot_table":
            u,v=table;order=s["display"]
            a=tuple(order[i] for i in u)
            # Explicit naive size extension: append all extra display slots.
            ps=tuple(tuple(order[i] for i in p)+tuple(order[4:]) for p in v)
        elif rule not in ("gold","first_mention_anchor"):raise ValueError(rule)
        value=answer(ps,a,q,nm,t)
        if rule=="first_mention_anchor" and t=="anchor":value=re.findall(r"[A-Z][0-9]{2}",r["prompt"].splitlines()[4])
        out[r["id"]]=value
    return out
def controls(rs):return {n:score(rs,predictions(rs,n)) for n in NAMES}
