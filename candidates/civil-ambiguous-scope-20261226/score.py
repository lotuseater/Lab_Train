"""Score evidence status separately from reference ambiguity; no inference run."""
from collections import defaultdict
import argparse,json,gzip
from pathlib import Path
from build import ROOT,SPLITS,LABELS,QUERIES
KEYS=("scope_labels","possible_labels","scope_ambiguous","label_underdetermined")
def validate(p):
    if not isinstance(p,dict) or not all(k in p for k in KEYS):return False
    m=p["scope_labels"];ls=p["possible_labels"]
    if not isinstance(m,dict) or not m or any(k not in ("1","2") or not isinstance(v,str) or v not in LABELS for k,v in m.items()):return False
    if not isinstance(ls,list) or any(not isinstance(v,str) or v not in LABELS for v in ls):return False
    if len(ls)!=len(set(ls)) or set(ls)!=set(m.values()):return False
    return type(p["scope_ambiguous"]) is bool and type(p["label_underdetermined"]) is bool and p["scope_ambiguous"]==(len(m)==2) and p["label_underdetermined"]==(len(ls)>1)
def gold(r):return {k:r[k] for k in KEYS}
def score(rows,pred):
    ids={r["id"] for r in rows}
    if len(ids)!=len(rows) or set(pred)-ids:raise ValueError("unknown or duplicate IDs")
    metrics={}
    for r in rows:
        p=pred.get(r["id"]);ok=validate(p)
        m=dict(present=p is not None,valid=ok,
            possible_label_exact=ok and set(p["possible_labels"])==set(r["possible_labels"]),
            scope_label_exact=ok and p["scope_labels"]==r["scope_labels"],
            scope_ambiguity_exact=ok and p["scope_ambiguous"]==r["scope_ambiguous"],
            underdetermination_exact=ok and p["label_underdetermined"]==r["label_underdetermined"])
        m["full_exact"]=all(m[k] for k in ("possible_label_exact","scope_label_exact","scope_ambiguity_exact","underdetermination_exact"))
        metrics[r["id"]]=m
    def summ(rs):return dict(total=len(rs),**{k:sum(metrics[r["id"]][k] for r in rs) for k in next(iter(metrics.values()))})
    buckets=defaultdict(list);worlds=defaultdict(list);langs=defaultdict(list)
    for r in rows:
        for k in (f"query={r['query']}",f"group={r['group_id']}",f"domain={r['domain']}",f"language={r['language']}"):
            buckets[k].append(r)
        if r["query"]=="ambiguous":
            buckets["ambiguous_divergent" if r["label_underdetermined"] else "ambiguous_same_status"].append(r)
        worlds[r["case_id"],r["language"]].append(r);langs[r["case_id"],r["query"]].append(r)
    if any({r["query"] for r in m}!=set(QUERIES) or len(m)!=3 for m in worlds.values()) or any(len(m)!=2 or {r["language"] for r in m}!={"uk","en"} for m in langs.values()):raise ValueError("incomplete contrast worlds")
    def pairs(m):return dict(total=len(m),all_full_exact=sum(all(metrics[r["id"]]["full_exact"] for r in v) for v in m.values()))
    return dict(overall=summ(rows),by_stratum={k:summ(v) for k,v in sorted(buckets.items())},
                all_three_queries=pairs(worlds),bilingual=pairs(langs))
def readp(path):
    out={}
    def strict(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    for line in Path(path).read_text().splitlines():
        p=json.loads(line,object_pairs_hook=strict);i=p.pop("id")
        if not isinstance(i,str) or i in out:raise ValueError("duplicate or invalid ID")
        out[i]=p
    return out
def readrows(s):
    with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:return [json.loads(l) for l in f]
def main():
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    print(json.dumps(score(readrows(a.split),readp(a.predictions)),indent=2,sort_keys=True))
if __name__=="__main__":main()
