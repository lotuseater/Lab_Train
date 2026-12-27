"""Strict separate scope and mathematical set metrics."""
import argparse,json
from pathlib import Path
from collections import Counter
from build import ROOT,read
FIELDS=("g","p","nf","pf","rf")
def pairs(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def parse(raw,codes):
    try:
        a=json.loads(raw,object_pairs_hook=pairs)
        if not isinstance(a,dict) or set(a)!=set((*FIELDS,"live")):return None
        x=a["live"]
        if not isinstance(x,list) or not x or any(not isinstance(c,str) or c not in codes for c in x) or len(set(x))!=len(x):return None
        if any(a[k] not in ("A","B","AB","-") for k in FIELDS):return None
        a["live"]=sorted(x);return a
    except (ValueError,TypeError):return None
def score(keys,preds):
    lookup={}
    for x in preds:
        if set(x)!={"id","raw"} or x["id"] in lookup:raise ValueError("prediction")
        lookup[x["id"]]=x["raw"]
    if set(lookup)!={k["id"] for k in keys}:raise ValueError("coverage")
    result={}
    for k in keys:
        a=parse(lookup[k["id"]],k["codes"]);g=k["answer"]
        for group in ("all","group:"+k["group"],"language:"+k["language"],"pattern:"+str(k["pattern"])):
            c=result.setdefault(group,Counter());c["n"]+=1
            if a is None:continue
            c["valid"]+=1
            for f in g:c[f+"_correct"]+=a[f]==g[f]
            c["values_joint"]+=all(a[f]==g[f] for f in FIELDS);c["joint"]+=a==g
            c["false_necessary_frontier"]+=any(x in a["nf"] and x not in g["nf"] for x in "AB")
            c["non_guaranteed_rf"]+=any(x in a["rf"] and x not in g["g"] for x in "AB")
    return {k:dict(v) for k,v in sorted(result.items())}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=["dev","test"]);p.add_argument("predictions",type=Path);a=p.parse_args()
    print(json.dumps(score(read(ROOT/f"{a.split}.key.ndjson.gz"),read(a.predictions)),indent=2))
