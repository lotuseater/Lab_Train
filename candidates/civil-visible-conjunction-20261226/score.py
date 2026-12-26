"""Strict whole-object scoring; no credit for fabricated or repeated sources."""
import argparse,json
from collections import Counter
from build import ROOT,read
FIELDS=("p1","n1","p2","n2")
def pairs(items):
    o={}
    for k,v in items:
        if k in o: raise ValueError("duplicate key")
        o[k]=v
    return o
def parse(raw,source):
    if not isinstance(raw,str):return None
    try:
        a=json.loads(raw,object_pairs_hook=pairs)
        if not isinstance(a,dict) or set(a)!=set((*FIELDS,"status")):return None
        if a["status"] not in ("S","R","C","U"):return None
        for f in FIELDS:
            v=a[f]
            if not isinstance(v,list) or any(not isinstance(x,str) or x not in source for x in v) or len(set(v))!=len(v):return None
            a[f]=sorted(v)
        return a
    except (ValueError,TypeError):return None
def closure(a):
    s=bool(a["p1"] and a["p2"]);r=bool(a["n1"] or a["n2"])
    return ("C" if r else "S") if s else ("R" if r else "U")
def score(keys,preds):
    k={x["id"]:x for x in keys};p={}
    for x in preds:
        if set(x)!={"id","raw"} or x["id"] in p or x["id"] not in k:raise ValueError("invalid prediction ID or schema")
        p[x["id"]]=x["raw"]
    if set(k)!=set(p):raise ValueError("missing predictions")
    out=Counter(n=len(k));gout={};lout={}
    for i,x in k.items():
        a=parse(p[i],x["sources"]);gold=x["answer"]
        g=gout.setdefault(x["group"],Counter());g["n"]+=1
        label=lout.setdefault(gold["status"],Counter());label["n"]+=1
        if a is None:continue
        t=all(a[f]==gold[f] for f in FIELDS);f=a["status"]==gold["status"]
        for c in (out,g,label):
            c["valid"]+=1;c["trace"]+=t;c["final"]+=f;c["joint"]+=t and f
            c["closure_consistent"]+=a["status"]==closure(a)
            c["final_right_trace_wrong"]+=f and not t
            c["stale_or_relay"]+=x["sources"][3] in sum((a[f] for f in FIELDS),[]) or (x["axes"][0]!=0 and x["sources"][0] in a["p1"])
    return {"total":dict(out),"groups":{g:dict(c) for g,c in sorted(gout.items())},"labels":{g:dict(c) for g,c in sorted(lout.items())}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=["dev","test"]);p.add_argument("predictions");a=p.parse_args()
    from pathlib import Path
    print(json.dumps(score(read(ROOT/f"{a.split}.key.ndjson"),read(Path(a.predictions))),indent=2))
