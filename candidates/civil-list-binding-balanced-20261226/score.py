"""Structured scoring for three relation bindings and individual evidence."""
from collections import defaultdict
from itertools import product
import argparse,json
from pathlib import Path
from build import LISTS,AUDIT_ROOTS,COUNTS,ROOTS,IMP,SPLITS,readrows
KEYS=("relevant_list","audit_root","relevant_count","aggregate_implication","label","for_roots","against_roots")
AXES=("membership","audit_binding","count_binding")
def gold(r):return {k:r[k] for k in KEYS}
def valid(p):
    if not isinstance(p,dict) or not all(k in p for k in KEYS) or p["relevant_list"] not in LISTS or p["audit_root"] not in AUDIT_ROOTS or type(p["relevant_count"]) is not int or p["relevant_count"] not in COUNTS or p["aggregate_implication"] not in IMP:return False
    for k in ("for_roots","against_roots"):
        v=p[k]
        if not isinstance(v,list) or any(not isinstance(x,str) or x not in ("A",p["audit_root"]) for x in v) or len(v)!=len(set(v)):return False
    pos,neg=set(p["for_roots"]),set(p["against_roots"])
    if pos&neg or p["label"]!=("conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown"):return False
    implied={0:"negative",2:"undetermined",4:"positive"}[p["relevant_count"]]
    sign="positive" if p["audit_root"] in pos else "negative" if p["audit_root"] in neg else "undetermined"
    return implied==p["aggregate_implication"]==sign
def metrics(r,p):
    ok=valid(p)
    m=dict(present=p is not None,valid=ok,**{k:ok and r[k]==p[k] for k in KEYS[:5]})
    m["roots"]=ok and all(set(r[k])==set(p[k]) for k in ("for_roots","against_roots"))
    m["binding"]=all(m[k] for k in ("relevant_list","audit_root","relevant_count"))
    m["full"]=m["binding"] and m["aggregate_implication"] and m["label"] and m["roots"]
    return m
def score(rows,pred):
    ids={r["id"] for r in rows}
    if not rows or len(ids)!=len(rows) or set(pred)-ids:raise ValueError("invalid IDs")
    mm={r["id"]:metrics(r,pred.get(r["id"])) for r in rows}
    buckets=defaultdict(list);cubes=defaultdict(dict);langs=defaultdict(list);wording=defaultdict(list)
    for r in rows:
        for k in ("group_id","domain","language","relevant_list","audit_root","relevant_count","label"):buckets[f"{k}={r[k]}"].append(r)
        key=r["family_id"],r["language"],r["wording"];f=tuple(r["flips"])
        if f in cubes[key]:raise ValueError("duplicate cube position")
        cubes[key][f]=r
        langs[r["case_id"],r["wording"]].append(r);wording[r["case_id"],r["language"]].append(r)
    if any(set(c)!=set(product(range(2),repeat=3)) for c in cubes.values()) or any(len(p)!=2 for p in (*langs.values(),*wording.values())):raise ValueError("incomplete cube or pair")
    def summ(rs):return dict(total=len(rs),**{k:sum(mm[r["id"]][k] for r in rs) for k in next(iter(mm.values()))})
    def both(ps):return dict(total=len(ps),**{"both_"+k:sum(all(mm[r["id"]][k] for r in p) for p in ps) for k in ("full","binding","label","roots","aggregate_implication")})
    edges=defaultdict(list)
    for c in cubes.values():
        for f,r in c.items():
            for i,k in enumerate(AXES):
                if f[i]==0:
                    f1=list(f);f1[i]=1
                    edges[k].append([r,c[tuple(f1)]])
    byaxis={k:dict(all=both(ps),label_changed=both([p for p in ps if p[0]["label"]!=p[1]["label"]]),label_same=both([p for p in ps if p[0]["label"]==p[1]["label"]]),roots_changed=both([p for p in ps if any(p[0][q]!=p[1][q] for q in ("for_roots","against_roots"))])) for k,ps in edges.items()}
    fullc=sum(all(mm[r["id"]]["full"] for r in c.values()) for c in cubes.values())
    labelc=sum(all(mm[r["id"]]["label"] for r in c.values()) for c in cubes.values())
    return dict(overall=summ(rows),strata={k:summ(v) for k,v in sorted(buckets.items())},axis_pairs=byaxis,cubes=dict(total=len(cubes),all_full=fullc,all_labels=labelc),bilingual=both(list(langs.values())),wording=both(list(wording.values())))
def readpred(path):
    def strict(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    out={}
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict);i=r.pop("id")
        if not isinstance(i,str) or i in out:raise ValueError("duplicate ID")
        out[i]=r
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    print(json.dumps(score(readrows(a.split),readpred(a.predictions)),sort_keys=True,indent=2))
