"""Score saved predictions; no model execution. Only prompt is model input."""
import argparse,json,gzip
from collections import defaultdict
from pathlib import Path
from build import ROOT,SPLITS,LABELS,ROOTS

ROOT_KEYS=("support_roots","against_roots")
COUNT_KEYS=("support_count","against_count")

def roots(p):
    present=[k in p for k in ROOT_KEYS]
    if not any(present):return None
    if not all(present):raise ValueError("both root fields are required")
    values=[]
    for k,c in zip(ROOT_KEYS,COUNT_KEYS):
        v=p[k]
        if not isinstance(v,list) or any(not isinstance(x,str) or x not in ROOTS for x in v):
            raise ValueError("invalid root identity")
        if len(v)!=len(set(v)) or len(v)!=p[c]:raise ValueError("root cardinality/uniqueness mismatch")
        values.append(frozenset(v))
    if values[0]&values[1]:raise ValueError("overlapping root sets")
    return tuple(values)

def score(rows,pred):
    gold={r["id"]:r for r in rows}
    if len(gold)!=len(rows) or set(pred)-set(gold):raise ValueError("unexpected IDs")
    for p in pred.values():
        if p["label"] not in LABELS or any(type(p[k]) is not int or not 0<=p[k]<=3 for k in ("support_count","against_count")):
            raise ValueError("invalid prediction")
    predicted_roots={i:roots(p) for i,p in pred.items()}
    keys=("label","support_count","against_count")
    def status(r):return pred.get(r["id"],{}).get("label")==r["label"]
    def correct(r):return all(pred.get(r["id"],{}).get(k)==r[k] for k in keys)
    def root_right(r):
        return predicted_roots.get(r["id"])==roots(r)
    def full(r):return correct(r) and root_right(r)
    def root_consistent(m):
        values=[predicted_roots.get(r["id"]) for r in m]
        return None not in values and len(set(values))==1
    def pair(m):
        return dict(total=len(m),both_exact=sum(all(map(correct,p)) for p in m),
                    both_root_exact=sum(all(map(root_right,p)) for p in m),
                    both_full_exact=sum(all(map(full,p)) for p in m))
    times=defaultdict(list);worlds=defaultdict(list);groups=defaultdict(list);bags=defaultdict(list)
    for r in rows:
        times[r["case_id"],r["template_id"]].append(r)
        worlds[r["case_id"],r["cutoff"]].append(r)
        groups[r["group_id"]].append(r)
        bags[r["template_id"],r["cutoff"]].append(r)
    if any(len(m)!=2 for m in times.values()):raise ValueError("incomplete snapshot pair")
    changed=[m for m in times.values() if m[0]["label"]!=m[1]["label"]]
    unchanged=[m for m in times.values() if m[0]["label"]==m[1]["label"]]
    same_counts=[m for m in unchanged if all(m[0][k]==m[1][k] for k in COUNT_KEYS)]
    same_label_count_changed=[m for m in unchanged if m not in same_counts]
    identity_only=[m for m in same_counts if roots(m[0])!=roots(m[1])]
    return dict(total=len(rows),missing=len(rows)-len(pred),label_correct=sum(map(status,rows)),
        root_predictions_present=sum(v is not None for v in predicted_roots.values()),
        root_predictions_missing=len(rows)-sum(v is not None for v in predicted_roots.values()),
        root_set_exact=sum(map(root_right,rows)),full_structured_exact=sum(map(full,rows)),
        snapshot_same_label_counts_changed=pair(same_label_count_changed),
        snapshot_identity_only=pair(identity_only),
        label_and_counts_correct=sum(map(correct,rows)),snapshot_changed=pair(changed),snapshot_unchanged=pair(unchanged),
        both_languages_both_questions=dict(total=len(worlds),exact=sum(all(map(correct,m)) for m in worlds.values()),
            root_exact=sum(all(map(root_right,m)) for m in worlds.values()),
            full_exact=sum(all(map(full,m)) for m in worlds.values()),
            root_consistent=sum(root_consistent(m) for m in worlds.values())),
        group_exact={k:[sum(map(correct,m)),len(m)] for k,m in groups.items()},
        group_full_exact={k:[sum(map(full,m)),len(m)] for k,m in groups.items()})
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
