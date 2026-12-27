import argparse,json
from collections import Counter
from pathlib import Path
from build import ROOT,read
def pairs(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("repeated key")
        d[k]=v
    return d
def parse(raw):
    try:
        x=json.loads(raw,object_pairs_hook=pairs)
        if not isinstance(x,dict) or set(x)!={"a","b","r","frontier"}:return None
        if any(x[k] not in v for k,v in dict(a=("G","M","N"),b=("G","M","N"),r=("A","B","E","I","X"),frontier=("A","B","AB","-")).items()):return None
        return x
    except (ValueError,TypeError):return None
def score(keys,preds):
    p={}
    for x in preds:
        if set(x)!={"id","raw"} or x["id"] in p:raise ValueError("schema or duplicate")
        p[x["id"]]=x["raw"]
    if set(p)!={k["id"] for k in keys}:raise ValueError("coverage")
    out={}
    for k in keys:
        a=parse(p[k["id"]]);gold=k["answer"];n=len(k["axes"])
        for group in ("all","language:"+k["language"],"group:"+k["group"],"relation:"+gold["r"]):
            c=out.setdefault(group,Counter())
            c["n"]+=1;c["worlds"]+=n
            if a is None:continue
            c["valid"]+=1
            for f in gold:c[f+"_correct"]+=a[f]==gold[f]
            c["joint"]+=a==gold
            c["world_joint"]+=n*(a==gold)
            c["non_guaranteed_in_frontier"]+=any(x in a["frontier"] and gold[x.lower()]!="G" for x in "AB")
            c["forced_single_in_I"]+=gold["r"]=="I" and a["frontier"] in ("A","B")
    return {k:dict(v) for k,v in sorted(out.items())}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=["dev","test"]);p.add_argument("predictions",type=Path);a=p.parse_args()
    print(json.dumps(score(read(ROOT/f"{a.split}.key.ndjson"),read(a.predictions)),indent=2))
