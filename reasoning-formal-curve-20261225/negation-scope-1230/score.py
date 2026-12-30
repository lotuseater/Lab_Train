"""Score one prediction per ID; missing/invalid answers count as wrong."""
import argparse,json
from collections import Counter,defaultdict
from pathlib import Path
from verify import load,lines

def score(keys,predictions):
    expected={q["id"] for r in keys for q in r["queries"]}
    pred={}
    for p in predictions:
        i=p["id"]
        if i not in expected or i in pred: raise ValueError("unexpected/repeated id: "+i)
        pred[i]=p["answer"].strip().lower() if isinstance(p["answer"],str) else ""
    buckets=defaultdict(Counter); world=defaultdict(list)
    for r in keys:
        lang=r["language"]; good={}; gold={}; offered={}
        for q in r["queries"]:
            ident=q["id"]; op=q["op"]; ans=q["answer"]; got=pred.get(ident)
            correct=got==ans
            good[op]=correct; gold[op]=ans; offered[op]=got
            for key in [lang,lang+"/"+op,lang+"/"+op+"/"+ans]:
                buckets[key].update(n=1,correct=int(correct),missing=int(ident not in pred))
        def count(name,condition,correct):
            if condition:buckets[lang+"/"+name].update(n=1,correct=int(correct))
        count("not-both-vs-neither",gold["not_and"]!=gold["neither"],good["not_and"] and good["neither"])
        count("de-morgan-both",True,good["not_and"] and good["not_a_or_not_b"] and good["not_or"] and good["neither"])
        count("scope-order",gold["a_and_not_b"]!=gold["not_a_and_b"],good["a_and_not_b"] and good["not_a_and_b"])
        count("all-ten",True,all(good.values()))
        world[r["group_id"]].append(all(good.values()))
    return {"scores":dict(sorted(buckets.items())),"all-twenty-bilingual":{"n":len(world),"correct":sum(len(v)==2 and all(v) for v in world.values())}}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("predictions",type=Path);a=p.parse_args()
    print(json.dumps(score(load(a.data,"held"),lines(a.predictions)),indent=2))
