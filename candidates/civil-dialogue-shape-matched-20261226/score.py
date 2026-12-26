"""Exact status/counts, paired contrasts and matched stratum all-label metrics."""
from collections import defaultdict
from itertools import combinations
import argparse,gzip,json
from pathlib import Path
from build import ROOT,SPLITS,LABELS
KEYS=("label","support_count","against_count")
def score(rows,pred):
    gold={r["id"]:r for r in rows}
    if len(gold)!=len(rows) or set(pred)-set(gold):raise ValueError("bad IDs")
    for r in pred.values():
        if r["label"] not in LABELS or any(type(r[k]) is not int or not 0<=r[k]<=2 for k in KEYS[1:]):raise ValueError("invalid prediction")
    def right(r,keys=KEYS):return all(pred.get(r["id"],{}).get(k)==r[k] for k in keys)
    strata=defaultdict(list);order=defaultdict(list);lang=defaultdict(list);groups=defaultdict(list)
    for r in rows:
        strata[r["group_id"],r["language"],r["order"]].append(r)
        order[r["case_id"],r["language"]].append(r)
        lang[r["case_id"],r["order"]].append(r)
        groups[r["group_id"]].append(r)
    contrasts=[(a,b) for m in strata.values() for a,b in combinations(m,2) if a["label"]!=b["label"]]
    def paired(pairs):return dict(total=len(pairs),both_exact=sum(all(map(right,m)) for m in pairs),both_label=sum(all(right(r,KEYS[:1]) for r in m) for m in pairs))
    return dict(total=len(rows),missing=len(rows)-len(pred),label_correct=sum(right(r,KEYS[:1]) for r in rows),exact=sum(map(right,rows)),
        contrasts=paired(contrasts),report_order=paired(list(order.values())),language=paired(list(lang.values())),
        matched_strata=dict(total=len(strata),all_exact=sum(all(map(right,m)) for m in strata.values())),
        groups={g:[sum(map(right,m)),len(m)] for g,m in groups.items()})
def main():
    p=argparse.ArgumentParser();p.add_argument("predictions",type=Path);p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    with gzip.open(ROOT/f"{a.split}.jsonl.gz","rt") as f:rows=[json.loads(l) for l in f]
    pred={}
    for l in a.predictions.read_text().splitlines():
        r=json.loads(l);i=r.pop("id")
        if i in pred:raise ValueError("duplicate predictions")
        pred[i]=r
    print(json.dumps(score(rows,pred),indent=2,sort_keys=True))
if __name__=="__main__":main()
