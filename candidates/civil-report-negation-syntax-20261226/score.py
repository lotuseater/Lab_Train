"""Strict source-resolved scorer with invariance and semantic-change contrasts."""
from collections import defaultdict
from itertools import combinations
import argparse,json
from pathlib import Path
from build import ROOTS,SIGNS,POL,SPLITS,readrows
KEYS=("label","for_roots","against_roots","unresolved_roots")
def gold(r):return {k:r[k] for k in KEYS}
def valid(p):
    if not isinstance(p,dict) or any(k not in p for k in KEYS):return False
    roots=[]
    for k in KEYS[1:]:
        a=p[k]
        if not isinstance(a,list) or any(not isinstance(x,str) or x not in ROOTS for x in a):return False
        roots.extend(a)
    if sorted(roots)!=list(ROOTS):return False
    a,b=p["for_roots"],p["against_roots"]
    return p["label"]==("conflicting" if a and b else "supported" if a else "refuted" if b else "unknown")
def metrics(r,p):
    v=valid(p);m=dict(present=p is not None,valid=v,label=v and r["label"]==p["label"])
    for k in KEYS[1:]:m[k]=v and set(r[k])==set(p[k])
    m["roots"]=all(m[k] for k in KEYS[1:]);m["full"]=m["label"] and m["roots"]
    return m
def pair_sets(rows):
    maps=defaultdict(dict);axis=("query_sign","style","order","language")
    for r in rows:
        coords=(r["group_id"],*r["signs"],r["query_sign"],r["style"],r["order"],r["language"])
        for i,k in enumerate(("source_A","source_B",*axis),1):
            b=maps[k].setdefault(coords[:i]+coords[i+1:],{})
            if coords[i] in b:raise ValueError("duplicate contrast coordinate")
            b[coords[i]]=r
    result={}
    for k,groups in maps.items():
        for b in groups.values():
            expected=set(SIGNS if k.startswith("source") else POL if k=="query_sign" else ("uk","en") if k=="language" else (0,1))
            if set(b)!=expected:raise ValueError("incomplete contrast")
            if k.startswith("source"):
                for x,y in combinations(SIGNS,2):result.setdefault(k+"_"+x+y,[]).append((b[x],b[y]))
            else:result.setdefault(k,[]).append(tuple(b.values()))
    return result
def score(rows,pred):
    ids={r["id"] for r in rows}
    if not rows or len(ids)!=len(rows) or set(pred)-ids:raise ValueError("bad IDs")
    mm={r["id"]:metrics(r,pred.get(r["id"])) for r in rows}
    def summ(rs):return dict(total=len(rs),**{k:sum(mm[r["id"]][k] for r in rs) for k in next(iter(mm.values()))})
    def both(ps):return dict(total=len(ps),**{"both_"+k:sum(all(mm[r["id"]][k] for r in p) for p in ps) for k in ("label","roots","full")})
    pairs=pair_sets(rows);groups=defaultdict(list);strata=defaultdict(list)
    for r in rows:
        groups[r["case_id"]].append(r)
        for k in ("language","domain","group_id","form","label","query_sign"):strata[k+"="+r[k]].append(r)
    if any(len(p)!=8 for p in groups.values()):raise ValueError("incomplete meaning-preserving set")
    return dict(overall=summ(rows),strata={k:summ(v) for k,v in sorted(strata.items())},variants=both(list(groups.values())),
                contrasts={k:dict(all=both(ps),label_changed=both([p for p in ps if p[0]["label"]!=p[1]["label"]]),label_same=both([p for p in ps if p[0]["label"]==p[1]["label"]]),roots_changed=both([p for p in ps if any(p[0][q]!=p[1][q] for q in KEYS[1:])])) for k,ps in pairs.items()})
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
