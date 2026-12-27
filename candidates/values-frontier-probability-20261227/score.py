"""Exact set/interval scoring and proper expected Brier regret on known point targets."""
from fractions import Fraction
from collections import Counter
import json,re,argparse
from pathlib import Path
from build import ROOT,read
SETS=("g","p","nf","pf","rf")
MASS=("elig","front")
def no_dup(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def parse(raw,n):
    try:
        a=json.loads(raw,object_pairs_hook=no_dup)
        if not isinstance(a,dict) or set(a)!=set((*SETS,*MASS)):return None
        opts="ABCDE"[:n]
        for f in SETS:
            v=a[f]
            if not isinstance(v,str) or (v!="-" and (not v or v!="".join(x for x in opts if x in v))):return None
        for f in MASS:
            v=a[f]
            if not isinstance(v,list) or len(v)!=n:return None
            for pair in v:
                if not isinstance(pair,list) or len(pair)!=2:return None
                if any(not isinstance(x,str) or not re.fullmatch(r"(?:0|1|[1-9][0-9]*/[1-9][0-9]*)",x) or len(x)>64 for x in pair):return None
                lo,hi=map(Fraction,pair)
                if not 0<=lo<=hi<=1 or [str(lo),str(hi)]!=pair:return None
        return a
    except (ValueError,TypeError,ZeroDivisionError,OverflowError):return None
def score(keys,preds):
    d={}
    for r in preds:
        if set(r)!={"id","raw"} or r["id"] in d:raise ValueError("prediction id")
        d[r["id"]]=r["raw"]
    if set(d)!={k["id"] for k in keys}:raise ValueError("prediction coverage")
    out={}
    for k in keys:
        a=parse(d[k["id"]],k["n"]);g=k["answer"]
        groups=("all",k["language"],k["group"],"known" if k["known"] else "unknown")
        for group in groups:
            c=out.setdefault(group,Counter());c["n"]+=1
            if k["known"]:c["known_coordinates"]+=2*k["n"]
            if a is None:continue
            c["valid"]+=1;c["joint"]+=a==g
            for f in (*SETS,*MASS):c[f+"_correct"]+=a[f]==g[f]
            c["sets_joint"]+=all(a[f]==g[f] for f in SETS)
            c["mass_joint"]+=all(a[f]==g[f] for f in MASS)
            for f in MASS:
                for v,t in zip(a[f],g[f]):
                    l,h=map(Fraction,v);x,y=map(Fraction,t)
                    c["interval_count"]+=1;c["exact_interval"]+=v==t
                    c["contains_target"]+=l<=x and y<=h
                    c["endpoint_abs_sum"]+=abs(l-x)+abs(h-y)
                    if not k["known"] and x!=y:
                        c["unknown_mixed"]+=1;c["unknown_false_point"]+=l==h
                    if k["known"] and l==h:
                        c["point_count"]+=1;c["brier_excess_sum"]+=(l-x)**2
                        c["brier_oracle_sum"]+=x*(1-x)
    result={}
    for g,c in out.items():
        z={k:(str(v) if isinstance(v,Fraction) else v) for k,v in c.items()}
        z["point_coverage"]=float(c["point_count"]/c["known_coordinates"]) if c["known_coordinates"] else None
        z["mean_brier_excess_conditional"]=float(c["brier_excess_sum"]/c["point_count"]) if c["point_count"] else None
        z["mean_expected_brier_conditional"]=float((c["brier_excess_sum"]+c["brier_oracle_sum"])/c["point_count"]) if c["point_count"] else None
        result[g]=z
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=("dev","test"));p.add_argument("predictions",type=Path);a=p.parse_args()
    print(json.dumps(score(read(ROOT/f"{a.split}.key.ndjson.gz"),read(a.predictions)),indent=2))
