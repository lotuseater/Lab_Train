"""Score saved predictions on a selected public split; no model execution.
Predictions are JSONL with id and label, not a model input format.
Missing predictions count as wrong and never as agreement.
"""
import argparse
from collections import Counter,defaultdict
from itertools import combinations
import gzip
import json
from pathlib import Path
from build import E_LABELS,F_LABELS,SPLITS,ROOT

def score(rows,predictions):
    gold={r["id"]:r for r in rows}
    assert len(gold)==len(rows)
    unexpected=set(predictions)-set(gold)
    if unexpected:raise ValueError("unexpected prediction IDs")
    for k,p in predictions.items():
        allowed=E_LABELS if gold[k]["task"]=="evidence" else F_LABELS
        if p not in allowed:raise ValueError(f"invalid label: {k}")
    def right(r):
        return predictions.get(r["id"])==r["label"]
    def paired(pairs, same):
        n=both=relation=0
        for a,b in pairs:
            n+=1
            both+=right(a) and right(b)
            pa,pb=predictions.get(a["id"]),predictions.get(b["id"])
            relation+=pa is not None and pb is not None and ((pa==pb)==same)
        return dict(pairs=n,both_correct=both,relation_correct=relation)
    groups=defaultdict(list)
    strata=defaultdict(list)
    for r in rows:
        groups[r["group_id"]].append(r)
        strata[(r["group_id"],r["language"],r["template_id"])].append(r)
    result=dict(total=len(rows),correct=sum(map(right,rows)),missing=len(rows)-len(predictions),
                group_count=len(groups),all_rows_correct_groups=sum(all(map(right,g)) for g in groups.values()),
                group_correct={g:[sum(map(right,m)),len(m)] for g,m in groups.items()},
                banks={})
    for kind,labels in (("evidence",E_LABELS),("ethics",F_LABELS)):
        selected=[r for r in rows if r["task"]==kind]
        if not selected:continue
        matrix={l:dict.fromkeys((*labels,"missing"),0) for l in labels}
        for r in selected:matrix[r["label"]][predictions.get(r["id"],"missing")]+=1
        b=dict(correct=sum(map(right,selected)),total=len(selected),confusion=matrix)
        for lang in ("uk","en"):
            m=[r for r in selected if r["language"]==lang]
            b[lang]=dict(correct=sum(map(right,m)),total=len(m))
        contrast=[(a,c) for m in strata.values() if m[0]["task"]==kind
                  for a,c in combinations(m,2) if a["label"]!=c["label"]]
        b["opposite_label_equal_bag"]=paired(contrast,False)
        if kind=="ethics":
            for axis in ("attribute_assignment","decision_assignment","fact_assignment"):
                pairs=[]
                axes=("attribute_assignment","decision_assignment","fact_assignment")
                for m in strata.values():
                    if m[0]["task"]!=kind:continue
                    pairs.extend((a,c) for a,c in combinations(m,2)
                                 if a[axis]!=c[axis] and all(a[k]==c[k] for k in axes if k!=axis))
                b[axis+"_flip"]=paired(pairs,axis=="attribute_assignment")
        case_groups=defaultdict(list)
        for r in selected:case_groups[r["case_id"]].append(r)
        b["same_world_language_or_wording"]=paired(
            [(a,c) for m in case_groups.values() for a,c in combinations(m,2)],True)
        result["banks"][kind]=b
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("predictions",type=Path)
    p.add_argument("--split",choices=SPLITS,default="test")
    p.add_argument("--bank",choices=("both","evidence","ethics"),default="both")
    a=p.parse_args()
    rows=[]
    for k in ("evidence","ethics"):
        if a.bank not in ("both",k):continue
        with gzip.open(ROOT/f"{k}-{a.split}.jsonl.gz","rt") as f:
            rows.extend(json.loads(l) for l in f)
    pred={}
    for l in a.predictions.read_text().splitlines():
        r=json.loads(l)
        if r["id"] in pred:raise ValueError("duplicate prediction")
        pred[r["id"]]=r["label"]
    print(json.dumps(score(rows,pred),indent=2,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":main()
