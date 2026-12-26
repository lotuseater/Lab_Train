"""Score saved predictions; no model execution. Only prompt is model input."""
import argparse,json,gzip
from collections import defaultdict
from pathlib import Path
from build import ROOT,SPLITS,LABELS

def score(rows,pred):
    gold={r["id"]:r for r in rows}
    if len(gold)!=len(rows) or set(pred)-set(gold):raise ValueError("unexpected IDs")
    for p in pred.values():
        if p["label"] not in LABELS or any(type(p[k]) is not int or not 0<=p[k]<=3 for k in ("support_count","against_count")):
            raise ValueError("invalid prediction")
    keys=("label","support_count","against_count")
    def status(r):return pred.get(r["id"],{}).get("label")==r["label"]
    def correct(r):return all(pred.get(r["id"],{}).get(k)==r[k] for k in keys)
    def pair(m):
        return dict(total=len(m),both_exact=sum(all(map(correct,p)) for p in m))
    times=defaultdict(list);worlds=defaultdict(list);groups=defaultdict(list);bags=defaultdict(list)
    for r in rows:
        times[r["case_id"],r["template_id"]].append(r)
        worlds[r["case_id"],r["cutoff"]].append(r)
        groups[r["group_id"]].append(r)
        bags[r["template_id"],r["cutoff"]].append(r)
    if any(len(m)!=2 for m in times.values()):raise ValueError("incomplete snapshot pair")
    changed=[m for m in times.values() if m[0]["label"]!=m[1]["label"]]
    unchanged=[m for m in times.values() if m[0]["label"]==m[1]["label"]]
    return dict(total=len(rows),missing=len(rows)-len(pred),label_correct=sum(map(status,rows)),
        label_and_counts_correct=sum(map(correct,rows)),snapshot_changed=pair(changed),snapshot_unchanged=pair(unchanged),
        both_languages_both_questions=dict(total=len(worlds),exact=sum(all(map(correct,m)) for m in worlds.values())),
        group_exact={k:[sum(map(correct,m)),len(m)] for k,m in groups.items()})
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
