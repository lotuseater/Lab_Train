import argparse,json
from collections import Counter
from pathlib import Path
from build import ROOT,read
def pairs(items):
    o={}
    for k,v in items:
        if k in o:raise ValueError("duplicate key")
        o[k]=v
    return o
def parse(raw,codes):
    try:
        a=json.loads(raw,object_pairs_hook=pairs)
        if not isinstance(a,dict) or set(a)!={"live","a","b","r","frontier"}:return None
        x=a["live"]
        if not isinstance(x,list) or not x or any(not isinstance(c,str) or c not in codes for c in x) or len(set(x))!=len(x):return None
        if any(a[k] not in values for k,values in dict(a=("G","M","N"),b=("G","M","N"),r=("A","B","E","I","X"),frontier=("A","B","AB","-")).items()):return None
        a["live"]=sorted(x);return a
    except (ValueError,TypeError):return None
def score(keys,preds):
    p={}
    for x in preds:
        if set(x)!={"id","raw"} or x["id"] in p:raise ValueError("prediction schema")
        p[x["id"]]=x["raw"]
    if set(p)!={k["id"] for k in keys}:raise ValueError("coverage")
    out={}
    for k in keys:
        a=parse(p[k["id"]],k["codes"]);g=k["answer"]
        for group in ("all","language:"+k["language"],"group:"+k["group"],"latest:"+("declaration" if k["declare_last"] else "withdrawal")):
            c=out.setdefault(group,Counter());c["n"]+=1
            if a is None:continue
            c["valid"]+=1
            for f in g:c[f+"_correct"]+=a[f]==g[f]
            c["values_joint"]+=all(a[f]==g[f] for f in ("a","b","r","frontier"))
            c["joint"]+=a==g
            c["ineligible_frontier"]+=any(x in a["frontier"] and g[x.lower()]!="G" for x in "AB")
    return {k:dict(v) for k,v in sorted(out.items())}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=["dev","test"]);p.add_argument("predictions",type=Path);a=p.parse_args()
    print(json.dumps(score(read(ROOT/f"{a.split}.key.ndjson.gz"),read(a.predictions)),indent=2))
