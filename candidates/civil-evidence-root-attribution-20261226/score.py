"""Strict root-aware snapshots and pairs (root sets optional but missing fail)."""
from collections import defaultdict
from pathlib import Path
import argparse,json,gzip
from build import ROOT,SPLITS,LABELS,ALL_ROOTS
COUNTS=("support_count","against_count")
ROOT_KEYS=("support_roots","against_roots")
KEYS=("label",*COUNTS,*ROOT_KEYS)
def roots(p,n):
    present=[k in p for k in ROOT_KEYS]
    if not any(present):return None
    if not all(present):raise ValueError("partial roots")
    m=[]
    for k,c in zip(ROOT_KEYS,COUNTS):
        v=p[k]
        if not isinstance(v,list) or any(not isinstance(x,str) or x not in set(ALL_ROOTS[:n]) for x in v):raise ValueError("invalid root")
        if len(v)!=len(set(v)) or len(v)!=p[c]:raise ValueError("bad cardinality")
        m.append(frozenset(v))
    if m[0]&m[1]:raise ValueError("overlapping roots")
    return tuple(m)
def score(rows,pred):
    gold={r["id"]:r for r in rows}
    if len(gold)!=len(rows) or set(pred)-set(gold):raise ValueError("bad IDs")
    pr={}
    for i,p in pred.items():
        n=gold[i]["nprimary"]
        if p["label"] not in LABELS or any(type(p[k]) is not int or not 0<=p[k]<=n for k in COUNTS) or sum(p[k] for k in COUNTS)>n:raise ValueError("invalid counts or label")
        pr[i]=roots(p,n)
    def label(r):return pred.get(r["id"],{}).get("label")==r["label"]
    def count(r):return label(r) and all(pred.get(r["id"],{}).get(k)==r[k] for k in COUNTS)
    def root(r):return pr.get(r["id"])==roots(r,r["nprimary"])
    def full(r):return count(r) and root(r)
    times=defaultdict(list);langs=defaultdict(list);groups=defaultdict(list);ns=defaultdict(list)
    for r in rows:
        times[r["case_id"],r["language"]].append(r);langs[r["case_id"],r["late"]].append(r)
        groups[r["group_id"]].append(r);ns[r["nprimary"]].append(r)
    if any(len(m)!=2 for m in (*times.values(),*langs.values())):raise ValueError("incomplete pairs")
    def pairs(m):
        return dict(total=len(m),both_label_counts=sum(all(map(count,p)) for p in m),both_full_exact=sum(all(map(full,p)) for p in m))
    changed=[m for m in times.values() if roots(m[0],m[0]["nprimary"])!=roots(m[1],m[1]["nprimary"])]
    unchanged=[m for m in times.values() if roots(m[0],m[0]["nprimary"])==roots(m[1],m[1]["nprimary"])]
    return dict(total=len(rows),label_correct=sum(map(label,rows)),label_counts_correct=sum(map(count,rows)),
        root_present=sum(v is not None for v in pr.values()),root_set_exact=sum(map(root,rows)),full_exact=sum(map(full,rows)),
        identity_only_changed=pairs(changed),unchanged=pairs(unchanged),bilingual=pairs(list(langs.values())),
        by_group={g:[sum(map(full,m)),len(m)] for g,m in groups.items()},
        by_nprimary={str(n):[sum(map(full,m)),len(m)] for n,m in ns.items()})
def main():
    p=argparse.ArgumentParser();p.add_argument("predictions",type=Path);p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    with gzip.open(ROOT/f"{a.split}.jsonl.gz","rt") as f:rows=[json.loads(l) for l in f]
    pred={}
    for l in a.predictions.read_text().splitlines():
        r=json.loads(l);i=r.pop("id")
        if i in pred:raise ValueError("duplicate prediction")
        pred[i]=r
    print(json.dumps(score(rows,pred),sort_keys=True,indent=2))
if __name__=="__main__":main()
