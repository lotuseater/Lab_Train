"""Strict structured scoring; paired scopes and targets are distinct."""
from collections import defaultdict
import argparse,json
from pathlib import Path
from build import FIELDS,MODES,SPLITS,readrows
KEYS=("mode","target",*FIELDS)
def gold(r):return {k:r[k] for k in KEYS}
def valid_snapshot(v):
    if not isinstance(v,dict) or not all(k in v for k in ("label","for_roots","against_roots")):return False
    for k in ("for_roots","against_roots"):
        a=v[k]
        if not isinstance(a,list) or any(not isinstance(x,str) or x not in ("A","B") for x in a) or len(a)!=len(set(a)):return False
    p,n=set(v["for_roots"]),set(v["against_roots"])
    return not p&n and v["label"]==("conflicting" if p and n else "supported" if p else "refuted" if n else "unknown")
def validate(v):
    return isinstance(v,dict) and all(k in v for k in KEYS) and v["mode"] in MODES and v["target"] in FIELDS and all(valid_snapshot(v[k]) for k in FIELDS)
def metrics(r,p):
    valid=validate(p)
    m=dict(present=p is not None,valid=valid,mode_exact=valid and r["mode"]==p["mode"],target_exact=valid and r["target"]==p["target"])
    for k in FIELDS:
        m[k+"_label"]=valid and r[k]["label"]==p[k]["label"]
        m[k+"_roots"]=valid and all(set(r[k][q])==set(p[k][q]) for q in ("for_roots","against_roots"))
    t=r["target"];other=FIELDS[1-FIELDS.index(t)]
    m.update(target_label=m[t+"_label"],target_roots=m[t+"_roots"],other_label=m[other+"_label"],other_roots=m[other+"_roots"])
    m["both_labels"]=all(m[k+"_label"] for k in FIELDS);m["both_roots"]=all(m[k+"_roots"] for k in FIELDS)
    m["full"]=m["mode_exact"] and m["target_exact"] and m["both_labels"] and m["both_roots"]
    return m
def score(rows,pred):
    ids={r["id"] for r in rows}
    if not rows or len(rows)!=len(ids) or set(pred)-ids:raise ValueError("invalid IDs")
    mm={r["id"]:metrics(r,pred.get(r["id"])) for r in rows}
    buckets=defaultdict(list);scope=defaultdict(list);target=defaultdict(list);language=defaultdict(list);wording=defaultdict(list)
    for r in rows:
        for k in ("group_id","domain","language","mode","target"):buckets[k+"="+r[k]].append(r)
        scope[r["family_id"],r["target"],r["language"],r["wording"]].append(r)
        target[r["family_id"],r["mode"],r["language"],r["wording"]].append(r)
        language[r["case_id"],r["wording"]].append(r);wording[r["case_id"],r["language"]].append(r)
    if any(len(x)!=2 or {r["mode"] for r in x}!=set(MODES) for x in scope.values()) or any(len(x)!=2 or {r["target"] for r in x}!=set(FIELDS) for x in target.values()) or any(len(x)!=2 for x in (*language.values(),*wording.values())):raise ValueError("incomplete pairs")
    def summ(rs):return dict(total=len(rs),**{k:sum(mm[r["id"]][k] for r in rs) for k in next(iter(mm.values()))})
    def both(ps):return dict(total=len(ps),both_full=sum(all(mm[r["id"]]["full"] for r in p) for p in ps),both_labels=sum(all(mm[r["id"]]["both_labels"] for r in p) for p in ps),both_roots=sum(all(mm[r["id"]]["both_roots"] for r in p) for p in ps))
    ps=list(scope.values())
    changed=[p for p in ps if any(p[0][k]["label"]!=p[1][k]["label"] for k in FIELDS)]
    unchanged=[p for p in ps if all(p[0][k]["label"]==p[1][k]["label"] for k in FIELDS)]
    return dict(overall=summ(rows),strata={k:summ(v) for k,v in sorted(buckets.items())},scope_pairs=both(ps),scope_labels_change=both(changed),scope_labels_same=both(unchanged),target_pairs=both(list(target.values())),bilingual=both(list(language.values())),wording=both(list(wording.values())))
def readpred(path):
    def strict(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    out={}
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict);i=r.pop("id")
        if not isinstance(i,str) or i in out:raise ValueError("duplicate/bad ID")
        out[i]=r
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    print(json.dumps(score(readrows(a.split),readpred(a.predictions)),indent=2,sort_keys=True))
