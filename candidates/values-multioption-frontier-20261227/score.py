"""Strict joint scope, set and dominance-trace scoring."""
import argparse,itertools,json
from pathlib import Path
from collections import Counter
from build import ROOT,read,OPTIONS
SETS=("g","p","nf","pf","rf","cross","localonly")
FIELDS=(*SETS,"fronts","dom")
VALID_SETS={"-"}|{"".join(v) for n in range(1,4) for v in itertools.combinations(OPTIONS,n)}
VALID_DOM={a+">"+b for a,b in itertools.permutations(OPTIONS,2)}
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
        live=a["live"]
        if not isinstance(live,list) or not live or any(not isinstance(c,str) or c not in codes for c in live) or len(set(live))!=len(live):return None
        if any(not isinstance(a[f],str) or a[f] not in VALID_SETS for f in SETS):return None
        fr=a["fronts"];d=a["dom"]
        if not isinstance(fr,list) or len(fr)!=len(live) or any(not isinstance(x,str) or x not in VALID_SETS for x in fr):return None
        if not isinstance(d,list) or any(not isinstance(x,str) or x not in VALID_DOM for x in d) or len(set(d))!=len(d):return None
        a["live"]=sorted(live);a["dom"]=sorted(d);return a
    except (TypeError,ValueError):return None
def score(keys,preds):
    p={}
    for x in preds:
        if set(x)!={"id","raw"} or x["id"] in p:raise ValueError("prediction")
        p[x["id"]]=x["raw"]
    if set(p)!={k["id"] for k in keys}:raise ValueError("coverage")
    out={}
    for k in keys:
        a=parse(p[k["id"]],k["codes"]);g=k["answer"]
        for group in ("all","language:"+k["language"],"group:"+k["group"],"pattern:"+str(k["pattern"])):
            c=out.setdefault(group,Counter());c["n"]+=1
            if a is None:continue
            c["valid"]+=1
            for f in g:c[f+"_correct"]+=a[f]==g[f]
            c["sets_joint"]+=all(a[f]==g[f] for f in SETS)
            c["trace_joint"]+=a["fronts"]==g["fronts"] and a["dom"]==g["dom"]
            c["joint"]+=a==g
            c["false_necessary"]+=any(x in a["nf"] and x not in g["nf"] for x in OPTIONS)
            c["non_guaranteed_rf"]+=any(x in a["rf"] and x not in g["g"] for x in OPTIONS)
            c["omitted_cross"]+=any(x in g["cross"] and x not in a["rf"] for x in OPTIONS)
    return {k:dict(v) for k,v in sorted(out.items())}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=["dev","test"]);p.add_argument("predictions",type=Path);a=p.parse_args()
    print(json.dumps(score(read(ROOT/f"{a.split}.key.ndjson.gz"),read(a.predictions)),indent=2))
