"""Deterministic prespecified design, not selected by model performance."""
import json,random
from pathlib import Path
from itertools import product
from graphs import *
ROOT=Path(__file__).resolve().parent
def generate():
    rng=random.Random(262026);used=set();out=[]
    # Both same-size test and size-extrapolation test. Mix same/changed
    # base cardinality; a degree-preserving 2-switch subset as well.
    plan=[("dev",(2,2,2),"switch","same"),("dev",(2,2,2),"replace","same"),
          ("dev",(2,2,2),"replace","different"),("dev",(2,2,2),"replace","same"),
          ("dev",(2,2,2),"replace","different"),("dev",(2,2,2),"replace","different"),
          ("dev",(2,2,2),"replace","same"),("dev",(2,2,2),"replace","different"),
          ("test",(2,2,2),"switch","different"),("test",(2,2,2),"replace","same"),
          ("test",(2,2,2),"replace","different"),("test",(2,2,2),"replace","same"),
          ("test",(2,2,3),"switch","same"),("test",(2,3,3),"switch","different"),
          ("test",(3,3,3),"switch","same"),("test",(3,3,3),"replace","different")]
    for index,(split,sizes,kind,condition) in enumerate(plan):
        for attempt in range(30000):
            g=[]
            for i,j in PAIRS:
                all_edges=list(product(range(sizes[i]),range(sizes[j])))
                g.append(frozenset(rng.sample(all_edges,rng.randint(2,len(all_edges)))))
            g=tuple(g);fg=feasible(g,sizes)
            if not fg:continue
            a=canonical(g,sizes)
            if a in used:continue
            hs=list(edits(g,sizes,kind));rng.shuffle(hs)
            for h,k in hs:
                fh=feasible(h,sizes)
                if not fh or fh==fg or (len(fh)==len(fg))!=(condition=="same"):continue
                b=canonical(h,sizes)
                if b==a or b in used:continue
                # want at least one nontrivial ambiguity; no selection by metric.
                if max(len(fh),len(fg))<2:continue
                used.update((a,b))
                out.append(dict(id=f"g{index+1:02d}",split=split,sizes=sizes,kind=kind,condition=condition,changed_relation=k,graphs=[encode(g),encode(h)]))
                break
            else:continue
            break
        else:raise RuntimeError(("no pair",index,plan[index]))
    return out
if __name__=="__main__":
    (ROOT/"graphs.json").write_text(json.dumps(generate(),indent=2)+"\n")
