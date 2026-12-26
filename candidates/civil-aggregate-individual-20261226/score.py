"""Strict aggregate scope, implication, individual label and source-set score."""
from collections import defaultdict
import argparse,json
from pathlib import Path
from build import SCOPES,IMPLICATIONS,ROOTS,SPLITS,readrows
KEYS=("scope","aggregate_implication","label","for_roots","against_roots")
def gold(r):return {k:r[k] for k in KEYS}
def valid(p):
    if not isinstance(p,dict) or not all(k in p for k in KEYS) or p["scope"] not in SCOPES or p["aggregate_implication"] not in IMPLICATIONS:return False
    for k in ("for_roots","against_roots"):
        v=p[k]
        if not isinstance(v,list) or any(not isinstance(x,str) or x not in ROOTS for x in v) or len(v)!=len(set(v)):return False
    pos,neg=set(p["for_roots"]),set(p["against_roots"])
    if pos&neg:return False
    if p["label"]!=("conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown"):return False
    g="positive" if "G" in pos else "negative" if "G" in neg else "undetermined"
    return p["aggregate_implication"]==g and not(p["scope"]=="excluded" and g!="undetermined")
def metrics(r,p):
    ok=valid(p)
    m=dict(present=p is not None,valid=ok,scope=ok and r["scope"]==p["scope"],implication=ok and r["aggregate_implication"]==p["aggregate_implication"],
      label=ok and r["label"]==p["label"],roots=ok and all(set(r[k])==set(p[k]) for k in ("for_roots","against_roots")))
    m["full"]=all(m[k] for k in ("scope","implication","label","roots"))
    return m
def score(rows,pred):
    ids={r["id"] for r in rows}
    if not rows or len(rows)!=len(ids) or set(pred)-ids:raise ValueError("invalid IDs")
    mm={r["id"]:metrics(r,pred.get(r["id"])) for r in rows}
    buckets=defaultdict(list);scope=defaultdict(list);attr=defaultdict(list);lang=defaultdict(list);wording=defaultdict(list)
    for r in rows:
        for k in ("group_id","domain","language","scope","aggregate_count","aggregate_implication","label"):buckets[f"{k}={r[k]}"].append(r)
        scope[r["family_id"],r["attribute"],r["language"],r["wording"]].append(r)
        attr[r["family_id"],r["scope"],r["language"],r["wording"]].append(r)
        lang[r["case_id"],r["wording"]].append(r);wording[r["case_id"],r["language"]].append(r)
    if any(len(p)!=2 or {r["scope"] for r in p}!=set(SCOPES) for p in scope.values()) or any(len(p)!=2 or {r["attribute"] for r in p}!={0,1} for p in attr.values()) or any(len(p)!=2 for p in (*lang.values(),*wording.values())):raise ValueError("incomplete pairs")
    def summ(rs):return dict(total=len(rs),**{k:sum(mm[r["id"]][k] for r in rs) for k in next(iter(mm.values()))})
    def both(ps):return dict(total=len(ps),**{"both_"+k:sum(all(mm[r["id"]][k] for r in p) for p in ps) for k in ("full","scope","implication","label","roots")})
    ps=list(scope.values())
    # Invariance is reported separately from correctness; missing/invalid fails.
    ap=list(attr.values());invariant=sum(all(valid(pred.get(r["id"])) for r in p) and all(pred[p[0]["id"]][k]==pred[p[1]["id"]][k] for k in ("scope","aggregate_implication","label")) and all(set(pred[p[0]["id"]][k])==set(pred[p[1]["id"]][k]) for k in ("for_roots","against_roots")) for p in ap)
    return dict(overall=summ(rows),strata={k:summ(v) for k,v in sorted(buckets.items())},scope_pairs=both(ps),
      scope_extreme=both([p for p in ps if p[0]["aggregate_count"]!=2]),scope_mixed=both([p for p in ps if p[0]["aggregate_count"]==2]),
      scope_label_change=both([p for p in ps if p[0]["label"]!=p[1]["label"]]),scope_label_same=both([p for p in ps if p[0]["label"]==p[1]["label"]]),
      attribute_pairs=dict(both(ap),invariant=invariant),bilingual=both(list(lang.values())),wording=both(list(wording.values())))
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
