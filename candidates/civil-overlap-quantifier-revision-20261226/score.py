"""Exact finite-label scorer with paired and group-level accounting."""
from collections import Counter, defaultdict
import argparse,json
from build import rows, LABELS, COMP, SPLITS, possible, label

def score(rs,pred):
    expect={r["id"] for r in rs}
    if set(pred)!=expect:raise ValueError("missing/extra prediction ids")
    if not all(isinstance(x,str) for x in pred.values()):raise ValueError("answer must be text")
    correct={r["id"]:pred[r["id"]].strip().casefold()==r["answer"] for r in rs}
    key=lambda r:(r["group_id"],r["language"],r["current"],r["other"],r["direct"],r["target"])
    index={key(r):r for r in rs}
    stats=defaultdict(lambda:[0,0])
    def add(k,ok):stats[k][0]+=int(ok);stats[k][1]+=1
    for r in rs:
        g,lang,a,b,c,t=key(r);ok=correct[r["id"]]
        for k in ("row",f"label:{r['label']}",f"language:{lang}",f"domain:{r['domain']}",f"group:{g}"):add(k,ok)
        # Removing a constraint means union over its complementary values.
        no_a=label(possible("all",b,c)|possible("notall",b,c),t)
        no_b=label(possible(a,"all",c)|possible(a,"notall",c),t)
        if no_a!=r["label"]:add("requires_current",ok)
        if no_b!=r["label"]:add("requires_second",ok)
        if no_a!=r["label"] and no_b!=r["label"]:add("requires_both",ok)
        if b<COMP[b]:
            other_twin=index[g,lang,a,COMP[b],c,t]
            changed=r["label"]!=other_twin["label"]
            add("second_changed_pair" if changed else "second_invariant_pair",ok and correct[other_twin["id"]])
        if a<COMP[a]:
            twin=index[g,lang,COMP[a],b,c,t]
            changed=r["label"]!=twin["label"]
            add("changed_pair" if changed else "invariant_pair",ok and correct[twin["id"]])
        if lang=="uk" and (g,"en",a,b,c,t) in index:
            add("translation_pair",ok and correct[index[g,"en",a,b,c,t]["id"]])
        if t==0:
            add("all_three_queries",all(correct[index[g,lang,a,b,c,i]["id"]] for i in range(3)))
    gs=[v for k,v in stats.items() if k.startswith("group:")]
    return dict(counts=dict(sorted(stats.items())),group_macro=sum(x/y for x,y in gs)/len(gs))
def read_predictions(path):
    pred={}
    with open(path) as f:
        for line in f:
            r=json.loads(line)
            if set(r)!={"id","answer"} or r["id"] in pred:raise ValueError("bad/duplicate prediction row")
            pred[r["id"]]=r["answer"]
    return pred
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--split",required=True,choices=SPLITS);p.add_argument("predictions");a=p.parse_args()
    print(json.dumps(score([r for r in rows() if r["split"]==a.split],read_predictions(a.predictions)),indent=2))
