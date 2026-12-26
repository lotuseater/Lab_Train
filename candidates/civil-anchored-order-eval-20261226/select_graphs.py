"""Deterministic criterion-based design; never select on actual model scores."""
import random,json
from pathlib import Path
from graph import *
ROOT=Path(__file__).resolve().parent
def generate():
    rng=random.Random(3858);used=set();out=[]
    # Matched and changed feasible-set cardinalities, held graph shape and size.
    plan=[("dev",4,"switch","same"),("dev",4,"replace","different"),
          ("dev",4,"replace","same"),("dev",4,"switch","different"),
          ("dev",4,"replace","same"),("dev",4,"replace","different"),
          ("dev",4,"replace","same"),("dev",4,"replace","different"),
          ("test",4,"replace","same"),("test",4,"replace","different"),
          ("test",4,"replace","same"),("test",4,"switch","different"),
          ("test",5,"switch","same"),("test",5,"switch","different"),
          ("test",5,"replace","same"),("test",5,"replace","different")]
    for idx,(split,n,kind,card) in enumerate(plan):
        universe=[(i,j) for i in range(n) for j in range(n) if i!=j]
        for _ in range(80000):
            g=frozenset(rng.sample(universe,rng.randint(n+2,min(len(universe)-1,2*n+3))))
            a=canonical(g,n)
            if a in used:continue
            p=paths(g,n)
            if len(p)<3:continue
            anchors=[e for e in sorted(g) if any(e in edges(x) for x in p) and any(e[::-1] in edges(x) for x in p)]
            rng.shuffle(anchors)
            hs=list(swap_edits(g,n,kind));rng.shuffle(hs)
            result=None
            for h in hs:
                b=canonical(h,n)
                if b in used or b==a:continue
                ph=paths(h,n)
                if len(ph)<3:continue
                for anchor in anchors:
                    if not any(anchor in edges(x) for x in ph) or not any(anchor[::-1] in edges(x) for x in ph):continue
                    fg=paths(g,n,anchor);fh=paths(h,n,anchor)
                    if not fg or not fh or fg==fh or (len(fg)==len(fh))!=(card=="same"):continue
                    if max(len(fg),len(fh))<2:continue
                    qs=[q for q in universe if set(q)!=set(anchor) and any(status(fg,z)!=status(fh,z) for z in (q,q[::-1])) and
                        any(status(f,q)!=status(f,q[::-1]) for f in (fg,fh))]
                    if not qs:continue
                    q=rng.choice(qs);result=(h,b,anchor,q);break
                if result:break
            if result:
                h,b,anchor,q=result
                order=list(range(n));rng.shuffle(order)
                rename=list(range(1,n))+[0];rng.shuffle(rename)
                # derangement, arbitrary nontrivial permutation; every label changes
                while any(i==j for i,j in enumerate(rename)):rng.shuffle(rename)
                used.update((a,b))
                out.append(dict(id=f"a{idx+1:02d}",split=split,n=n,kind=kind,card=card,anchor=anchor,query=q,
                                display=order,rename=rename,graphs=[sorted(g),sorted(h)]))
                break
        else:raise RuntimeError((idx,n,kind,card))
    return out
if __name__=="__main__":(ROOT/"graphs.json").write_text(json.dumps(generate(),indent=2)+"\n")
