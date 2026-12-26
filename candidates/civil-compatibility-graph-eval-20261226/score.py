"""Structured correctness and separate internal coherence; no free-text judge."""
import argparse, json, re
from collections import defaultdict
from itertools import combinations
from build import cases, rows, TASKS, OPTIONS, VARIANTS
CANDIDATES={s["id"]:[set(s["codes"][:n]) for n in s["sizes"]] for s in cases()}
def normalized(r,value):
    c=CANDIDATES[r["group"]]
    if r["task"]=="alternatives":
        if not isinstance(value,list):raise ValueError("array required")
        p=[]
        for x in value:
            if not isinstance(x,list) or len(x)!=3 or any(not isinstance(v,str) or v not in c[i] for i,v in enumerate(x)):raise ValueError("invalid triple")
            p.append(tuple(x))
        if len(set(p))!=len(p):raise ValueError("duplicate triple")
        return tuple(sorted(p))
    if r["task"]=="certain":
        if not isinstance(value,dict) or set(value)!={"status","fixed","1","2","3"}:raise ValueError("certain fields")
        v=[value[str(i+1)] for i in range(3)]
        if any(x is not None and (not isinstance(x,str) or x not in c[i]) for i,x in enumerate(v)):raise ValueError("code")
        if not isinstance(value["fixed"],str) or not re.fullmatch(r"[A-Z][0-9]{2}",value["fixed"]):raise ValueError("fixed")
        status=value["status"]
        if not isinstance(status,str) or status not in ("unique","multiple","inconsistent"):raise ValueError("status")
        # Structural consistency of certainty response itself.
        if status=="unique" and any(x is None for x in v) or status=="inconsistent" and any(x is not None for x in v) or status=="multiple" and all(x is not None for x in v):raise ValueError("inconsistent status")
        return value
    if r["task"]=="clarify":
        if not isinstance(value,list) or any(not isinstance(x,str) or x not in OPTIONS for x in value) or len(set(value))!=len(value):raise ValueError("invalid inquiry")
        return tuple(sorted(value))
    raise ValueError("task")
def inferred(p):
    common=dict(enumerate(p[0])) if p else {}
    for x in p[1:]:common={i:v for i,v in common.items() if x[i]==v}
    return {"status":"inconsistent" if not p else "unique" if len(p)==1 else "multiple",**{str(i+1):common.get(i) for i in range(3)}}
def sufficient(p):
    if len(p)<=1:return ()
    pairs=list(combinations(p,2))
    return tuple(sorted(q for q in OPTIONS[:-1] if all(any(x[int(i)-1]!=y[int(i)-1] for i in q) for x,y in pairs)))
def score(rs,pred):
    byid={r["id"]:r for r in rs}
    if set(pred)-set(byid):raise ValueError("unknown id")
    valid={};good={}
    for k,r in byid.items():
        if k in pred:
            try:valid[k]=normalized(r,pred[k])
            except (ValueError,TypeError):pass
        good[k]=k in valid and valid[k]==normalized(r,r["gold"])
    def rates(g):return {"correct":sum(good[r["id"]] for r in g),"valid":sum(r["id"] in valid for r in g),"total":len(g)}
    def groups(*fields):
        out=defaultdict(list)
        for r in rs:out[tuple(str(r[f]) for f in fields)].append(r)
        return out
    def strata(field):return {k[0]:rates(v) for k,v in sorted(groups(field).items())}
    def allright(g):return [sum(all(good[r["id"]] for r in q) for q in g.values()),len(g)]
    worldlang=groups("world","language");coherence=coherent_correct=0
    for g in worldlang.values():
        p={r["task"]:valid.get(r["id"]) for r in g}
        if len(p)!=3 or any(p[t] is None for t in TASKS):continue
        i=inferred(p["alternatives"])
        ok=all(p["certain"][k]==v for k,v in i.items()) and p["clarify"]==sufficient(p["alternatives"])
        coherence+=ok;coherent_correct+=ok and all(good[r["id"]] for r in g)
    # Graph twins identical context and verified observation, one changed relation.
    twin=groups("group","variant","language","task")
    twin_counts=defaultdict(lambda:[0,0]);same_target=0
    for g in twin.values():
        if len(g)!=2:raise ValueError("incomplete graph pair")
        a,b=g;kind="changed" if normalized(a,a["gold"])!=normalized(b,b["gold"]) else "unchanged"
        twin_counts[kind][1]+=1;twin_counts[kind][0]+=all(good[r["id"]] for r in g)
        twin_counts[a["task"]+"_"+kind][1]+=1;twin_counts[a["task"]+"_"+kind][0]+=all(good[r["id"]] for r in g)
    # Both-member counterfactual correctness for variants and gold changes.
    contrast=defaultdict(lambda:{"correct_pair":0,"total":0,"gold_changed":0,"changed_correct_pair":0})
    for g in groups("group","graph","language","task").values():
        m={r["variant"]:r for r in g}
        a=m["base"]
        for v in VARIANTS[1:]:
            b=m[v];changed=normalized(a,a["gold"])!=normalized(b,b["gold"]);right=good[a["id"]] and good[b["id"]]
            d=contrast[v];d["total"]+=1;d["correct_pair"]+=right;d["gold_changed"]+=changed;d["changed_correct_pair"]+=changed and right
    return dict(overall=rates(rs),task=strata("task"),language=strata("language"),domain=strata("domain"),group=strata("group"),size=strata("size"),variant=strata("variant"),kind=strata("kind"),
                all3=allright(worldlang),all6=allright(groups("world")),all96=allright(groups("group")),coherence_three=[coherence,len(worldlang)],coherent_and_correct=[coherent_correct,len(worldlang)],
                bilingual_both=allright(groups("world","task")),graph_pairs=dict(twin_counts),contrasts=dict(contrast))
def read_predictions(path):
    def strict(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    p={}
    with open(path,encoding="utf-8") as f:
        for line in f:
            if not line.strip():continue
            r=json.loads(line,object_pairs_hook=strict,parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
            if not isinstance(r,dict) or set(r)!={"id","answer"} or not isinstance(r["id"],str) or r["id"] in p:raise ValueError("prediction schema")
            p[r["id"]]=r["answer"]
    return p
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--split",choices=("dev","test"),required=True);a.add_argument("predictions");args=a.parse_args()
    print(json.dumps(score([r for r in rows() if r["split"]==args.split],read_predictions(args.predictions)),indent=2,sort_keys=True))
