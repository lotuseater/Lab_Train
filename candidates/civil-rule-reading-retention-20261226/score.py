"""Independent public panel score: exact whole-label answer, paired group contrasts."""
from collections import defaultdict
from pathlib import Path
import argparse,json,unicodedata
from build import rows,SPLITS,LABELS,WORLDS,ASYMMETRIC
def canonical(text):
    if not isinstance(text,str):raise ValueError("answer must be text")
    return unicodedata.normalize("NFC",text).strip().casefold()
def read(path):
    def strict(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    pred={}
    for line in Path(path).read_text().splitlines():
        obj=json.loads(line,object_pairs_hook=strict)
        if (not isinstance(obj,dict) or set(obj)!={"id","answer"} or not isinstance(obj["id"],str)
            or not isinstance(obj["answer"],str) or obj["id"] in pred):
            raise ValueError("invalid prediction")
        pred[obj["id"]]=obj["answer"]
    return pred
def score(rs,pred):
    ids={r["id"] for r in rs}
    if len(rs)!=len(ids) or set(pred)!=ids:raise ValueError("IDs must match exactly")
    correct={r["id"]:canonical(pred[r["id"]])==r["answer"] for r in rs}
    def grp(*fields):
        out=defaultdict(list)
        for r in rs:out[tuple(r[k] for k in fields)].append(r)
        return out
    def count(rr):return dict(correct=sum(correct[r["id"]] for r in rr),total=len(rr))
    def strata(f):return {k[0]:count(v) for k,v in sorted(grp(f).items())}
    groups=grp("group_id");pairs=grp("group_id","language")
    if any(len(v)!=14 for v in groups.values()) or any({r["world"] for r in v}!=set(WORLDS) or len(v)!=7 for v in pairs.values()):
        raise ValueError("incomplete groups")
    per=[{r["world"]:correct[r["id"]] for r in v} for v in pairs.values()]
    both=lambda w:[sum(x["base"] and x[w] for x in per),len(per)]
    permutation={}
    for key in ("asymmetric","symmetric"):
        vs=[v for v in pairs.values() if (v[0]["operation"] in ASYMMETRIC)==(key=="asymmetric")]
        permutation[key]=[sum(all(correct[r["id"]] for r in v if r["world"] in ("perm_a","perm_b")) for v in vs),len(vs)]
    lang_pairs=grp("group_id","world")
    if any(len(v)!=2 for v in lang_pairs.values()):raise ValueError("missing language pair")
    return dict(overall=count(rs),language=strata("language"),operation=strata("operation"),world=strata("world"),
                group_macro=sum(count(v)["correct"]/len(v) for v in groups.values())/len(groups),
                all_group_correct=[sum(all(correct[r["id"]] for r in v) for v in groups.values()),len(groups)],
                both_base_changed=both("changed"),both_base_missing=both("missing"),
                both_base_irrelevant=both("irrelevant"),permutation_pair_both_correct=permutation,both_language_correct=[sum(all(correct[r["id"]] for r in v) for v in lang_pairs.values()),len(lang_pairs)])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--split",choices=SPLITS,required=True);p.add_argument("predictions");a=p.parse_args()
    print(json.dumps(score([r for r in rows() if r["split"]==a.split],read(a.predictions)),sort_keys=True,indent=2))
