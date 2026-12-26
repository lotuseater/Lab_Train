"""Structured evidence/roots, time-pair, bilingual, and wording score."""
from collections import defaultdict
from pathlib import Path
import argparse,json,gzip
from build import ROOT,SPLITS,LABELS,MODES,RELATIONS,relation
KEYS=("update_type","early","late","comparison")
def gold(r):return {k:r[k] for k in KEYS}
def valid_snapshot(s):
    if not isinstance(s,dict) or not all(k in s for k in ("label","for_roots","against_roots")):return False
    roots=[]
    for k in ("for_roots","against_roots"):
        v=s[k]
        if not isinstance(v,list) or any(not isinstance(x,str) or x not in ("A","B") for x in v) or len(v)!=len(set(v)):return False
        roots.append(set(v))
    p,n=roots
    if p&n:return False
    label="conflicting" if p and n else "supported" if p else "refuted" if n else "unknown"
    return s["label"]==label
def validate(p):
    return isinstance(p,dict) and all(k in p for k in KEYS) and p["update_type"] in MODES and valid_snapshot(p["early"]) and valid_snapshot(p["late"]) and p["comparison"]==relation(p["early"]["label"],p["late"]["label"])
def root_equal(a,b):return all(set(a[k])==set(b[k]) for k in ("for_roots","against_roots"))
def metrics(r,p):
    valid=validate(p)
    m=dict(present=p is not None,valid=valid,update_exact=valid and p["update_type"]==r["update_type"],comparison_exact=valid and p["comparison"]==r["comparison"])
    for k in ("early","late"):
        m[k+"_label_exact"]=valid and p[k]["label"]==r[k]["label"]
        m[k+"_root_exact"]=valid and root_equal(p[k],r[k])
    m["both_labels_exact"]=m["early_label_exact"] and m["late_label_exact"]
    m["both_roots_exact"]=m["early_root_exact"] and m["late_root_exact"]
    m["full_exact"]=all(m[k] for k in ("update_exact","comparison_exact","both_labels_exact","both_roots_exact"))
    return m
def score(rows,pred):
    ids={r["id"] for r in rows}
    if len(ids)!=len(rows) or set(pred)-ids:raise ValueError("unexpected IDs")
    byid={r["id"]:metrics(r,pred.get(r["id"])) for r in rows}
    buckets=defaultdict(list);pairs=defaultdict(list);langs=defaultdict(list);wording=defaultdict(list)
    for r in rows:
        for k in ("group_id","domain","language","update_type","comparison"):
            buckets[f"{k}={r[k]}"].append(r)
        pairs[r["pair_id"],r["language"],r["question"]].append(r)
        langs[r["case_id"],r["question"]].append(r)
        wording[r["case_id"],r["language"]].append(r)
    if any(len(p)!=2 or {r["update_type"] for r in p}!=set(MODES) for p in pairs.values()) or any(len(p)!=2 for p in (*langs.values(),*wording.values())):raise ValueError("incomplete contrasts")
    def summ(rs):return dict(total=len(rs),**{k:sum(byid[r["id"]][k] for r in rs) for k in next(iter(byid.values()))})
    def both(ms):
        return dict(total=len(ms),both_full_exact=sum(all(byid[r["id"]]["full_exact"] for r in p) for p in ms),both_label_exact=sum(all(byid[r["id"]]["both_labels_exact"] for r in p) for p in ms),
                    both_roots_exact=sum(all(byid[r["id"]]["both_roots_exact"] for r in p) for p in ms))
    pr=list(pairs.values())
    return dict(overall=summ(rows),by_stratum={k:summ(v) for k,v in sorted(buckets.items())},
        correction_new_pairs=both(pr),late_label_changed=both([p for p in pr if p[0]["late"]["label"]!=p[1]["late"]["label"]]),
        late_label_unchanged=both([p for p in pr if p[0]["late"]["label"]==p[1]["late"]["label"]]),
        comparison_changed=both([p for p in pr if p[0]["comparison"]!=p[1]["comparison"]]),
        comparison_unchanged=both([p for p in pr if p[0]["comparison"]==p[1]["comparison"]]),
        bilingual=both(list(langs.values())),wording=both(list(wording.values())))
def readp(path):
    out={}
    def strict(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict);i=r.pop("id")
        if not isinstance(i,str) or i in out:raise ValueError("duplicate or invalid ID")
        out[i]=r
    return out
def readrows(s):
    with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:return [json.loads(l) for l in f]
def main():
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,default="test");a=p.parse_args()
    print(json.dumps(score(readrows(a.split),readp(a.predictions)),sort_keys=True,indent=2))
if __name__=="__main__":main()
