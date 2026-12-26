"""Evaluate saved predictions; no model invocation."""
from collections import defaultdict
import json,gzip,argparse
from pathlib import Path
from build import ROOT,SPLITS,LABELS
KEYS=("label","support_count","against_count")

def score(rows,pred):
    gold={r["id"]:r for r in rows}
    if len(gold)!=len(rows) or set(pred)-set(gold):raise ValueError("unknown or duplicate IDs")
    for p in pred.values():
        if p["label"] not in LABELS or any(type(p[k]) is not int or not 0<=p[k]<=2 for k in KEYS[1:]):raise ValueError("invalid prediction")
    def right(r,keys=KEYS):return all(pred.get(r["id"],{}).get(k)==r[k] for k in keys)
    result=dict(total=len(rows),missing=len(rows)-len(pred),label_correct=sum(right(r,KEYS[:1]) for r in rows),exact=sum(right(r) for r in rows))
    axes=("direction","syntax","style","order","language")
    for ax in axes:
        groups=defaultdict(list)
        for r in rows:
            key=(r["group_id"],r["first_sign"],r["second_sign"],*(r[k] for k in axes if k!=ax))
            groups[key].append(r)
        changed=[m for m in groups.values() if len(m)==2 and tuple(m[0][k] for k in KEYS)!=tuple(m[1][k] for k in KEYS)]
        invariant=[m for m in groups.values() if len(m)==2 and m not in changed]
        result[ax]={name:dict(total=len(m),both_exact=sum(all(map(right,p)) for p in m),both_label=sum(all(right(r,KEYS[:1]) for r in p) for p in m)) for name,m in (("changed",changed),("invariant",invariant))}
    by_group=defaultdict(list)
    for r in rows:by_group[r["group_id"]].append(r)
    result["groups"]={g:[sum(map(right,rs)),len(rs)] for g,rs in by_group.items()}
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("predictions",type=Path);p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    with gzip.open(ROOT/f"{a.split}.jsonl.gz","rt") as f:rows=[json.loads(l) for l in f]
    pred={}
    for line in a.predictions.read_text().splitlines():
        r=json.loads(line);i=r.pop("id")
        if i in pred:raise ValueError("duplicate prediction ID")
        pred[i]=r
    print(json.dumps(score(rows,pred),sort_keys=True,indent=2))
if __name__=="__main__":main()
