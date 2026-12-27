"""Exhaustive bounded DEV controls, not inference or a new corpus."""
import itertools,json,re
from collections import Counter
from replay import *
def renamed(prompt,ledger,mapping):
    return re.sub(r"\b[A-Z]{2}\d{3}\b",lambda m:mapping[m.group()] if m.group() in mapping else m.group(),prompt)
def rename_set(facts,mapping):
    return frozenset((f,mapping[x]) for f,x in facts)
def audit():
    rows=load_dev();tot=Counter();modes={x:[] for x in ("gold","minimal","empty","drop_p2","stale","relay","wrong_status")}
    by={}
    for p,k,l in rows:
        g=closure(l.facts);tot["rows"]+=1;tot["gold_"+g]+=1
        minima=minimal_witnesses(l.facts)
        tot["multi_minimal"]+=len(minima)>1
        tot["proper_minimal"]+=any(s<l.facts for s in minima)
        tot["minimal_count"]+=len(minima)
        tot["unknown_empty_is_not_positive_proof"]+=g=="U"
        choose=min(minima,key=lambda s:sorted(s))
        for s in subsets(l.facts):
            tot["live_subsets"]+=1
            for label in "SRUC":
                x=evaluate(l,json.dumps(answer(s,label)))
                expect=closure(s)==g and label==g
                check(x["witness_joint"]==expect and x["live_subset"],"live subset witness")
                check(x["joint"]==(s==l.facts and label==g),"exact")
                check(x["minimal"]==(s in minima and label==g),"minimal")
                tot["subset_label_checks"]+=1
            for f,x in itertools.product(FIELDS,l.sources):
                if (f,x) in l.facts:continue
                # Every false atom, injected in every live subset, must fail.
                v=evaluate(l,json.dumps(answer(s|{(f,x)},g)))
                check(v["false_atom"] and not v["witness_joint"],"false atom")
                tot["false_atom_checks"]+=1
        src=sorted(l.sources)
        for perm in itertools.permutations(src):
            m=dict(zip(src,perm));r=replay(renamed(p["prompt"],l,m))
            check(r.facts==rename_set(l.facts,m) and r.relay==m[l.relay] and r.replaced==m[l.replaced],"rename")
            check(minimal_witnesses(r.facts)==frozenset(rename_set(s,m) for s in minima),"proof equivariance")
            tot["source_relabelings"]+=1
        controls={
            "gold":answer(l.facts,g),"minimal":answer(choose,g),"empty":answer(frozenset(),g),
            "drop_p2":answer(frozenset((f,x) for f,x in l.facts if f!="p2"),g),
            "stale":answer(l.facts|{("p1",l.replaced)},g),
            "relay":answer(l.facts|{("p1",l.relay)},g),
            "wrong_status":answer(l.facts,{"S":"U","U":"R","R":"C","C":"S"}[g])}
        for mode,a in controls.items():modes[mode].append(dict(id=p["id"],raw=json.dumps(a)))
    by={k:score_predictions(rows,v)["total"] for k,v in modes.items()}
    return dict(kind="deterministic DEV replay and artificial responses; no model",enumeration=dict(tot),controls=by)
if __name__=="__main__":print(json.dumps(audit(),indent=2,sort_keys=True))
