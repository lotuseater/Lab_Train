"""Recover observed roles/wording from rendered text; accumulate independent scoped roots."""
from itertools import product
from build import DIRS,SIGNS,VIEWS,ROOTS,INSTRUCTIONS,report,question
def one(xs):
    xs=list(xs)
    if len(xs)!=1:raise ValueError("ambiguous line")
    return xs[0]
def check(r,st,f):
    l=r["language"];ls=r["prompt"].splitlines();n=st["names"]
    if len(ls)!=6 or ls[0]!=st["context"].format(xn=n["X"]["n"],yn=n["Y"]["n"]) or ls[1]!=f"X — {n['X']['n']}; Y — {n['Y']['n']}." or ls[5]!=INSTRUCTIONS[l]:raise ValueError("context")
    ds=[];ss=[]
    ledger={d:{"p":set(),"n":set()} for d in DIRS}
    for i,k in enumerate(ROOTS,2):
        d,s=one((d,s) for d,s in product(DIRS,SIGNS) if report(st,f,k,d,s)==ls[i])
        ds.append(d);ss.append(s)
        if s!="u":ledger[d][s].add(k)
    q,v=one((d,v) for d,v in product(DIRS,VIEWS) if question(st,f,d,v)==ls[4])
    p,n=ledger[q]["p"],ledger[q]["n"];label={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(p),bool(n)]
    if (ds,ss,q,v,q[0],q[1],label,sorted(p),sorted(n))!=tuple(r[k] for k in ("source_directions","source_signs","query_direction","query_view","actor","recipient","label","for_roots","against_roots")):raise ValueError("gold mismatch")
    return True
