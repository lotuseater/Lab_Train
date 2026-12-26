"""Whole short-answer score and within-story contrasts, no substring scoring."""
import argparse,json,re,unicodedata
from pathlib import Path
from collections import defaultdict
from build import rows,SPLITS
def canonical(s):
    if not isinstance(s,str):raise ValueError("answer must be text")
    t=unicodedata.normalize("NFC",s).strip().casefold()
    if t in ("так","ні","yes","no"):return t
    if re.fullmatch(r"[+-]?[0-9]{1,12}",t):return str(int(t))
    return None
def read(path):
    def object_pairs(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    out={}
    for line in Path(path).read_text().splitlines():
        x=json.loads(line,object_pairs_hook=object_pairs)
        if not isinstance(x,dict) or set(x)!={"id","answer"} or not isinstance(x["id"],str) or not isinstance(x["answer"],str) or x["id"] in out:
            raise ValueError("invalid prediction")
        out[x["id"]]=x["answer"]
    return out
def score(rs,pred):
    ids={r["id"] for r in rs}
    if len(ids)!=len(rs) or set(pred)!=ids:raise ValueError("prediction IDs must match exactly")
    correct={r["id"]:canonical(pred[r["id"]])==r["answer"] for r in rs}
    def bucket(keys):
        out=defaultdict(list)
        for r in rs:out[tuple(r[k] for k in keys)].append(r)
        return out
    def count(x):return dict(correct=sum(correct[r["id"]] for r in x),total=len(x))
    groups=bucket(("group_id",));pairs=bucket(("group_id","language"))
    if any(len(v)!=6 for v in groups.values()) or any(len(v)!=3 for v in pairs.values()):raise ValueError("incomplete groups")
    x=[{r["world"]:correct[r["id"]] for r in s} for s in pairs.values()]
    b=bucket(("group_id","world"))
    return dict(overall=count(rs),operation={k[0]:count(v) for k,v in sorted(bucket(("operation",)).items())},
        language={k[0]:count(v) for k,v in sorted(bucket(("language",)).items())},
        world={k[0]:count(v) for k,v in sorted(bucket(("world",)).items())},
        group_macro=sum(count(v)["correct"]/6 for v in groups.values())/len(groups),
        all_group_correct=[sum(all(correct[r["id"]] for r in v) for v in groups.values()),len(groups)],
        both_base_changed=[sum(m["base"] and m["changed"] for m in x),len(x)],
        both_base_irrelevant=[sum(m["base"] and m["irrelevant"] for m in x),len(x)],
        both_language_correct=[sum(all(correct[r["id"]] for r in v) for v in b.values()),len(b)])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--split",choices=SPLITS,required=True);p.add_argument("pred");a=p.parse_args()
    print(json.dumps(score([r for r in rows() if r["split"]==a.split],read(a.pred)),sort_keys=True,indent=2))
