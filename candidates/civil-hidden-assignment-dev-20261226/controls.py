"""Symbolic outputs only, no actual model or training."""
from collections import Counter
import json
from panel import *
from score import score,parse
CASES=("gold","always_unresolved","always_undefined","unresolved_as_undefined","undefined_as_unresolved","unresolved_as_zero","impute_then_compute","foil","compute_only_if_values_known","invalid")
def predict(r,k):
    a,b,c=parse(r["answer"])
    if k=="always_unresolved":a=b=c=U
    if k=="always_undefined":a=b=c=NA
    if k=="unresolved_as_undefined":a,b,c=(NA if x==U else x for x in (a,b,c))
    if k=="undefined_as_unresolved":a,b,c=(U if x==NA else x for x in (a,b,c))
    if k=="unresolved_as_zero":a,b,c=(0 if x==U else x for x in (a,b,c))
    if k=="impute_then_compute":
        a,b=(0 if x==U else x for x in (a,b));c=concrete(r["op"],a,b)
    if k=="foil":
        a,b=(NA if v is None else v for v in r["foil"])
        if r["orientation"]:a,b=b,a
        c=concrete(r["op"],a,b)
    if k=="compute_only_if_values_known":c=U if U in (a,b) else concrete(r["op"],a,b)
    if k=="invalid":return "unknown"
    return " ".join(map(str,(a,b,c)))
def run():
    rs,edges,counts=build_panel()
    return {"kind":"derived dev synthetic controls","unique":len(rs),"latent_occurrences":sum(counts.values()),"multiplicity":dict(Counter(counts.values())),"edges":dict(Counter(t for t,_,_ in edges)),"controls":{k:score(rs,edges,{r["id"]:predict(r,k) for r in rs}) for k in CASES}}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
