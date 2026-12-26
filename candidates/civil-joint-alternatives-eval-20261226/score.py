"""Strict structured scoring. Each prompt asks exactly one task."""
import argparse, collections, itertools, json, re
from build import rows, stories, TASKS, VARIANTS

CODES = {s["id"]: set(s["codes"]) for s in stories()}
OPTIONS={"first","second","both","other"}
def normalized(row,value):
    codes=CODES[row["group"]]
    if row["task"]=="certain":
        if not isinstance(value,dict) or set(value)!={"first","second","fixed"}: raise ValueError("certain fields")
        if any(v is not None and (not isinstance(v,str) or v not in codes) for v in (value["first"],value["second"])): raise ValueError("invalid position")
        if value["first"] is not None and value["first"]==value["second"]: raise ValueError("same code")
        if not isinstance(value["fixed"],str) or not re.fullmatch(r"[A-Z][0-9]{2}",value["fixed"]): raise ValueError("fixed code")
        return value
    if row["task"]=="alternatives":
        if not isinstance(value,list) or not value: raise ValueError("empty alternatives")
        pairs=[]
        for p in value:
            if not isinstance(p,list) or len(p)!=2 or any(not isinstance(x,str) or x not in codes for x in p) or p[0]==p[1]:
                raise ValueError("invalid assignment")
            pairs.append(tuple(p))
        if len(set(pairs))!=len(pairs): raise ValueError("duplicate assignment")
        return tuple(sorted(pairs))
    if row["task"]=="clarify":
        if not isinstance(value,list) or any(not isinstance(x,str) or x not in OPTIONS for x in value) or len(set(value))!=len(value):
            raise ValueError("invalid clarification")
        return tuple(sorted(value))
    raise ValueError("unknown task")

def pairs_intersection(pairs):
    present=set((i,v) for i,v in enumerate(pairs[0]))
    for p in pairs[1:]: present.intersection_update(enumerate(p))
    return dict(present)

def sufficient(pairs):
    # Independent pairwise collision test, not the generation projection code.
    if len(pairs)==1: return ()
    unresolved=list(itertools.combinations(pairs,2))
    return tuple(sorted(["both"]+[name for i,name in enumerate(("first","second")) if all(a[i]!=b[i] for a,b in unresolved)]))

def score(rs,pred):
    byid={r["id"]:r for r in rs}
    if set(pred)-set(byid): raise ValueError("unknown id")
    valid={};good={}
    for id,r in byid.items():
        if id in pred:
            try: valid[id]=normalized(r,pred[id])
            except (TypeError,ValueError): pass
        good[id]=id in valid and valid[id]==normalized(r,r["gold"])
    def rates(sub):
        return {"correct":sum(good[r["id"]] for r in sub),"valid":sum(r["id"] in valid for r in sub),"present":sum(r["id"] in pred for r in sub),"total":len(sub)}
    def buckets(field):
        return {v:rates([r for r in rs if r[field]==v]) for v in sorted(set(r[field] for r in rs))}
    def grouped(fields):
        g=collections.defaultdict(list)
        for r in rs:g[tuple(r[f] for f in fields)].append(r)
        return g
    languages=grouped(("world","language"))
    coherent=0;coherent_correct=0;coherent_ids={}
    for key,group in languages.items():
        p={r["task"]:valid.get(r["id"]) for r in group}
        ok=False
        if all(t in p and p[t] is not None for t in TASKS):
            inter=pairs_intersection(p["alternatives"])
            ok=(p["certain"]["first"]==inter.get(0) and p["certain"]["second"]==inter.get(1) and p["clarify"]==sufficient(p["alternatives"]))
        coherent+=ok; coherent_correct+=ok and all(good[r["id"]] for r in group);coherent_ids[key]=ok
    def all_correct(groups):
        return [sum(all(good[r["id"]] for r in g) for g in groups.values()),len(groups)]
    bilingual=grouped(("world","task"))
    agree=[sum(len(g)==2 and all(r["id"] in valid for r in g) and valid[g[0]["id"]]==valid[g[1]["id"]] for g in bilingual.values()),len(bilingual)]
    # Counterfactual group across independently prompted tasks. Base vs
    # unsupported guess should be invariant and exact; fixed fact never changes.
    contrast={}
    by_variant=grouped(("group","language","task"))
    for variant in VARIANTS[1:]:
        count=both=changed=0;invariant=0;changed_correct=0
        for g in by_variant.values():
            a,b=({r["variant"]:r for r in g}[v] for v in ("base",variant))
            aid,bid=a["id"],b["id"];count+=1
            both+=good[aid] and good[bid]
            same=normalized(a,a["gold"])==normalized(b,b["gold"])
            changed+=not same
            invariant+=same and aid in valid and bid in valid and valid[aid]==valid[bid]
            changed_correct+=(not same) and good[aid] and good[bid]
        contrast[variant]={"both_correct":both,"total":count,"gold_changed":changed,"unchanged_agreement":invariant,"changed_both_correct":changed_correct}
    fixed_stable=0;fixed_correct=0
    fixed_groups=grouped(("group","language"))
    for g in fixed_groups.values():
        q=[r for r in g if r["task"]=="certain"]
        if all(r["id"] in valid for r in q):
            f={valid[r["id"]]["fixed"] for r in q}
            fixed_stable+=len(f)==1
            fixed_correct+=all(valid[r["id"]]["fixed"]==r["gold"]["fixed"] for r in q)
    return {"overall":rates(rs),"task":buckets("task"),"language":buckets("language"),
            "domain":buckets("domain"),"group":buckets("group"),"variant":buckets("variant"),
            "all_three_per_language":all_correct(languages),
            "all_six_per_world":all_correct(grouped(("world",))),
            "all_42_per_story":all_correct(grouped(("group",))),
            "coherence_three":[coherent,len(languages)],"coherent_and_correct":[coherent_correct,len(languages)],
            "bilingual_agreement":agree,"bilingual_both_correct":all_correct(bilingual),
            "fixed_stability":[fixed_stable,len(fixed_groups)],"fixed_correct_every_variant":[fixed_correct,len(fixed_groups)],
            "contrasts":contrast}

def no_duplicate_keys(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError("duplicate JSON key")
        result[k]=v
    return result
def read_predictions(path):
    p={}
    with open(path,encoding="utf-8") as f:
        for line in f:
            if not line.strip():continue
            data=json.loads(line,object_pairs_hook=no_duplicate_keys,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
            if not isinstance(data,dict) or set(data)!={"id","answer"} or not isinstance(data["id"],str) or data["id"] in p:
                raise ValueError("prediction schema or duplicate id")
            p[data["id"]]=data["answer"]
    return p
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--split",choices=("dev","test"),required=True)
    a.add_argument("predictions")
    args=a.parse_args()
    print(json.dumps(score([r for r in rows() if r["split"]==args.split],read_predictions(args.predictions)),sort_keys=True,indent=2))
if __name__=="__main__":main()
