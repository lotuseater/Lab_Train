"""Strict output, interval endpoint, provenance and insufficient-coverage metrics."""
import json,re,argparse
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
from build import ROOT,read
SETS=("g","p","nf","pf","rf")
MASS=("elig","front")
FIELDS=("active","posterior",*SETS,*MASS)
def nodup(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def interval(v):
    if not isinstance(v,list) or len(v)!=2 or any(not isinstance(x,str) or len(x)>80 or not re.fullmatch(r"(?:0|1|[1-9][0-9]*/[1-9][0-9]*)",x) for x in v):return False
    l,h=map(F,v);return 0<=l<=h<=1 and [str(l),str(h)]==v
def parse(raw,n):
    try:
        v=json.loads(raw,object_pairs_hook=nodup)
        if not isinstance(v,dict) or set(v)!=set(FIELDS):return None
        a=v["active"];allowed={"r"+str(i) for i in range(1,7 if n==3 else 10)}
        if not isinstance(a,list) or not a or not all(isinstance(x,str) and x in allowed for x in a) or sorted(set(a))!=a:return None
        opts="ABCD"[:n]
        for f in SETS:
            x=v[f]
            if not isinstance(x,str) or (x!="-" and (not x or x!="".join(y for y in opts if y in x))):return None
        if not interval(v["posterior"]):return None
        for f in MASS:
            if not isinstance(v[f],list) or len(v[f])!=n or not all(interval(x) for x in v[f]):return None
        return v
    except (ValueError,TypeError,ZeroDivisionError,OverflowError):return None
def score(keys,preds):
    d={}
    for p in preds:
        if set(p)!={"id","raw"} or p["id"] in d:raise ValueError("prediction id")
        d[p["id"]]=p["raw"]
    if set(d)!={x["id"] for x in keys}:raise ValueError("coverage")
    out={}
    for k in keys:
        a=parse(d[k["id"]],k["n"]);t=k["answer"]
        for g in ("all",k["language"],k["group"]):
            c=out.setdefault(g,Counter());c["n"]+=1;c["target_intervals"]+=1+2*k["n"]
            if a is None:continue
            c["valid"]+=1;c["joint"]+=a==t
            for f in FIELDS:c[f+"_correct"]+=a[f]==t[f]
            c["sets_joint"]+=all(a[f]==t[f] for f in SETS)
            c["mass_joint"]+=all(a[f]==t[f] for f in MASS)
            for x,y in zip([a["posterior"],*a["elig"],*a["front"]],[t["posterior"],*t["elig"],*t["front"]]):
                l,h=map(F,x);L,H=map(F,y)
                c["intervals"]+=1;c["interval_exact"]+=x==y;c["contains_target"]+=l<=L and H<=h
                c["undercoverage"]+=l>L or h<H;c["unjustified_point"]+=l==h and L<H
                c["endpoint_abs_sum"]+=abs(l-L)+abs(h-H)
    return {g:{k:str(v) if isinstance(v,F) else v for k,v in c.items()} for g,c in out.items()}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=("dev","test"));p.add_argument("predictions",type=Path);a=p.parse_args()
    print(json.dumps(score(read(ROOT/f"{a.split}.key.ndjson.gz"),read(a.predictions)),indent=2))
