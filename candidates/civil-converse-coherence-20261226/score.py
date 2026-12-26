"""Per-question correctness, separate-view consistency, cross-role coherence."""
from collections import defaultdict
from itertools import combinations,product
from pathlib import Path
import argparse,json
from build import DIRS,SIGNS,VIEWS,ROOTS,SPLITS,readrows
KEYS=("actor","recipient","label","for_roots","against_roots")
def gold(r):return {k:r[k] for k in KEYS}
def normalize(p):
    if not isinstance(p,dict) or any(k not in p for k in KEYS) or p["actor"] not in ("X","Y") or p["recipient"] not in ("X","Y") or p["actor"]==p["recipient"]:raise ValueError("roles")
    pos,neg=p["for_roots"],p["against_roots"]
    for v in (pos,neg):
        if not isinstance(v,list) or any(not isinstance(x,str) or x not in ROOTS for x in v) or len(v)!=len(set(v)):raise ValueError("roots")
    if set(pos)&set(neg):raise ValueError("root intersection")
    label="conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown"
    if p["label"]!=label:raise ValueError("label")
    return dict(actor=p["actor"],recipient=p["recipient"],label=label,for_roots=sorted(pos),against_roots=sorted(neg))
def metrics(r,p):
    g=gold(r)
    try:v=normalize(p)
    except (TypeError,ValueError,KeyError):v=None
    ok=v is not None
    role=ok and all(v[k]==g[k] for k in KEYS[:2])
    roots=ok and all(v[k]==g[k] for k in KEYS[3:])
    return dict(present=p is not None,valid=ok,role=role,label=ok and v["label"]==g["label"],roots=roots,full=role and roots)
def pairs(rows):
    byworld=defaultdict(dict);bycase=defaultdict(list);by_source=defaultdict(dict)
    for r in rows:
        k=(r["query_direction"],r["language"],r["query_view"]);w=byworld[r["world_id"]]
        if k in w:raise ValueError("duplicate view")
        w[k]=r;bycase[r["case_id"]].append(r)
        da,db=r["source_directions"];sa,sb=r["source_signs"]
        for key,v,rest in (("A_direction",da,(sa,db,sb)),("B_direction",db,(da,sa,sb)),("A_sign",sa,(da,db,sb)),("B_sign",sb,(da,sa,db))):
            co=(r["group_id"],*rest,*k);p=by_source[key].setdefault(co,{})
            if v in p:raise ValueError("duplicate source contrast")
            p[v]=r
    out=defaultdict(list)
    for w in byworld.values():
        if set(w)!=set(product(DIRS,("uk","en"),VIEWS)):raise ValueError("incomplete world")
        out["all12"].append(list(w.values()))
        for d in DIRS:
            for l in ("uk","en"):
                out["all3"].append([w[d,l,v] for v in VIEWS])
                for a,b in combinations(VIEWS,2):out[a+"_"+b].append([w[d,l,a],w[d,l,b]])
            for v in VIEWS:out["language"].append([w[d,l,v] for l in ("uk","en")])
        for l,v in product(("uk","en"),VIEWS):out["query_reverse"].append([w[d,l,v] for d in DIRS])
    for p in bycase.values():
        if len(p)!=6:raise ValueError("incomplete case")
        out["all6"].append(p)
    for key,groups in by_source.items():
        want=DIRS if key.endswith("direction") else SIGNS
        for p in groups.values():
            if set(p)!=set(want):raise ValueError("incomplete source counterfactual")
            for a,b in combinations(want,2):out[key if len(want)==2 else key+"_"+a+b].append([p[a],p[b]])
    return dict(out)
def score(rows,pred):
    ids={r["id"] for r in rows}
    if not rows or len(ids)!=len(rows) or set(pred)-ids:raise ValueError("invalid IDs")
    mm={r["id"]:metrics(r,pred.get(r["id"])) for r in rows};canonical={}
    for r in rows:
        try:canonical[r["id"]]=normalize(pred.get(r["id"]))
        except (ValueError,TypeError,KeyError):canonical[r["id"]]=None
    def consistent(ps):
        vs=[canonical[r["id"]] for r in ps];return all(v is not None and v==vs[0] for v in vs)
    def world_coherent(ps):
        a=[r for r in ps if r["query_direction"]=="XY"];b=[r for r in ps if r["query_direction"]=="YX"]
        if not consistent(a) or not consistent(b):return False
        x,y=canonical[a[0]["id"]],canonical[b[0]["id"]]
        return x["actor"]==y["recipient"] and x["recipient"]==y["actor"] and not (set(x["for_roots"]+x["against_roots"])&set(y["for_roots"]+y["against_roots"]))
    def summ(rs):return dict(total=len(rs),**{k:sum(mm[r["id"]][k] for r in rs) for k in next(iter(mm.values()))})
    def both(ps):return dict(total=len(ps),**{"all_"+k:sum(all(mm[r["id"]][k] for r in p) for p in ps) for k in ("role","label","roots","full")})
    ps=pairs(rows);strata=defaultdict(list)
    for r in rows:
        for k in ("language","group_id","domain","relation","query_view","query_direction","label"):strata[k+"="+r[k]].append(r)
    sameviews=("all3","all6","active_converse","active_passive","converse_passive","language")
    return dict(overall=summ(rows),strata={k:summ(v) for k,v in sorted(strata.items())},
        contrasts={k:both(v) for k,v in ps.items()},
        coherence={**{k:[sum(consistent(p) for p in ps[k]),len(ps[k])] for k in sameviews},"world12":[sum(world_coherent(p) for p in ps["all12"]),len(ps["all12"])]},
        changed_label={k:both([p for p in ps[k] if p[0]["label"]!=p[1]["label"]]) for k in ("query_reverse","A_direction","B_direction")},
        same_label={k:both([p for p in ps[k] if p[0]["label"]==p[1]["label"]]) for k in ("query_reverse","A_direction","B_direction")})
def readpred(path):
    def strict(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    out={}
    for l in Path(path).read_text().splitlines():
        r=json.loads(l,object_pairs_hook=strict);i=r.pop("id")
        if not isinstance(i,str) or i in out:raise ValueError("duplicate ID")
        out[i]=r
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    print(json.dumps(score(readrows(a.split),readpred(a.predictions)),sort_keys=True,indent=2))
