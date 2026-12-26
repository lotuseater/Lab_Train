"""Strict finite whole answers. Separate slot selection, calculation and abstention."""
from collections import defaultdict
import argparse,json,re
from pathlib import Path
from build import rows,SPLITS,computed
FIELDS=("group_id","language","difficulty","owner","slot","edit","scope","time","copy","task")
OTHER={"difficulty":{"small":"large","large":"small"},"owner":{0:1,1:0},"slot":{0:1,1:0},
       "edit":{"replace":"withdraw","withdraw":"replace"},"scope":{0:1,1:0},
       "time":{"early":"current","current":"early"},"copy":{False:True,True:False}}
def key(r):return tuple(r[k] for k in FIELDS)
def parse_atom(s):
    if s=="?":return True,None
    if re.fullmatch(r"[+-]?[0-9]{1,12}",s):return True,int(s)
    return False,None

def canonical(task,text):
    if not isinstance(text,str):return None
    parts=text.strip().split()
    if len(parts)!=(2 if task=="select" else 1):return None
    parsed=[parse_atom(x) for x in parts]
    if not all(ok for ok,_ in parsed):return None
    # tuple distinguishes invalid output (None) from legitimate missing (None,).
    return tuple(v for _,v in parsed)

def score(rs,pred):
    if not rs or len({r["split"] for r in rs})!=1 or set(pred)!={r["id"] for r in rs}:raise ValueError("exact complete split IDs required")
    if any(not isinstance(x,str) for x in pred.values()):raise ValueError("text answer required")
    index={key(r):r for r in rs}
    if len(index)!=len(rs):raise ValueError("duplicate keys")
    gold={r["id"]:canonical(r["task"],r["answer"]) for r in rs}
    if any(v is None for v in gold.values()):raise ValueError("invalid reference")
    got={r["id"]:canonical(r["task"],pred[r["id"]]) for r in rs}
    right={i:x==gold[i] for i,x in got.items()}
    stats=defaultdict(lambda:[0,0]);group=defaultdict(lambda:[0,0])
    def add(name,ok):stats[name][0]+=int(ok);stats[name][1]+=1
    for r in rs:
        i=r["id"];t=r["task"];ok=right[i];g=gold[i];v=got[i]
        add("rows",ok);add(t,ok);add(t+":language:"+r["language"],ok)
        add(t+":operation:"+r["operation"],ok);add(t+":difficulty:"+r["difficulty"],ok)
        add(t+":invalid",v is None);add(t+(":missing_required" if None in g else ":defined"),ok)
        group[r["group_id"]][0]+=ok;group[r["group_id"]][1]+=1
        if t=="select":
            for j in range(2):
                add("slot_"+str(j),v is not None and v[j]==g[j])
                if g[j] is None:add("slot_missing_recall",v is not None and v[j] is None)
                else:add("slot_false_abstention",v is not None and v[j] is None)
            mate=index[key(r)[:-1]+("compute",)];j=mate["id"];w=got[j]
            add("joint_selection_compute",ok and right[j])
            add("arithmetic_consistency",v is not None and w is not None and (computed(r["operation"],v),)==w)
            if ok:add("compute_given_correct_selection",right[j])
            else:
                add("compute_correct_despite_wrong_selection",right[j])
                if v is not None and w is not None:add("wrong_selection_consistent_compute",(computed(r["operation"],v),)==w)
        elif g[0] is None:add("compute_missing_recall",v==(None,))
        else:add("compute_false_abstention",v==(None,))
        for name,m in OTHER.items():
            k=list(key(r));j=FIELDS.index(name);changed=m[k[j]]
            # fixed orientation from map insertion order; each pair counted once
            if k[j]!=next(iter(m)):continue
            k[j]=changed;twin=index[tuple(k)]
            tag="changed" if gold[i]!=gold[twin["id"]] else "invariant"
            add(t+":"+name+":"+tag,ok and right[twin["id"]])
        if r["language"]=="uk":
            k=list(key(r));k[1]="en";twin=index[tuple(k)]
            add(t+":bilingual_agreement",v is not None and got[twin["id"]] is not None and v==got[twin["id"]])
            add(t+":bilingual_both_correct",ok and right[twin["id"]])
    return dict(counts=dict(sorted(stats.items())),groups=len(group),per_group=dict(sorted(group.items())),
                group_macro=sum(a/b for a,b in group.values())/len(group))

def read_predictions(path):
    out={}
    def strict(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict)
        if set(r)!={"id","answer"} or not isinstance(r["id"],str) or r["id"] in out:raise ValueError("bad row")
        out[r["id"]]=r["answer"]
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--split",required=True,choices=SPLITS);p.add_argument("predictions");a=p.parse_args()
    print(json.dumps(score([r for r in rows() if r["split"]==a.split],read_predictions(a.predictions)),indent=2,sort_keys=True))
