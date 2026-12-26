"""Dev-only pinned shared helpers; no model or training."""
from pathlib import Path
from collections import defaultdict
import hashlib,json
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent.parent
def verify():
    total=0
    for line in (ROOT/"SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(REPO/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("source drift "+p)
        total+=1
    return total
def strict(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out
def read(path):
    out={}
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict)
        if not isinstance(r,dict) or set(r)!={"id","answer"} or not isinstance(r["id"],str) or r["id"] in out or not isinstance(r["answer"],str):raise ValueError("prediction schema")
        out[r["id"]]=r["answer"]
    return out
def complete(rows,pred):
    ids=[x["id"] for x in rows]
    if len(set(ids))!=len(ids) or set(ids)!=set(pred) or any(not isinstance(v,str) for v in pred.values()):raise ValueError("complete exact IDs required")
def counter():return defaultdict(lambda:[0,0])
def add(d,k,v):d[k][0]+=int(bool(v));d[k][1]+=1
def macro(group_counts,metric):
    vals=[c[metric][0]/c[metric][1] for c in group_counts.values() if metric in c and c[metric][1]]
    if not vals:return dict(groups=0,macro=None,loo_range=None)
    loo=[(sum(vals)-v)/(len(vals)-1) for v in vals] if len(vals)>1 else []
    return dict(groups=len(vals),macro=sum(vals)/len(vals),loo_range=[min(loo),max(loo)] if loo else None)
