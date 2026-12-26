"""Small graph definitions; topology equivalence up to slot and code permutations."""
from itertools import product, permutations, combinations
from functools import lru_cache
PAIRS=((0,1),(0,2),(1,2))
def feasible(graph,sizes,binding=()):
    return tuple(x for x in product(*(range(n) for n in sizes)) if all((x[i],x[j]) in rel for (i,j),rel in zip(PAIRS,graph)) and all(x[i]==v for i,v in binding))
@lru_cache(maxsize=None)
def canonical(graph,sizes):
    best=None
    for p in permutations(range(3)):
        ns=tuple(sizes[i] for i in p)
        # Canonical sorted sizes; positional permutation includes role swaps.
        if ns!=tuple(sorted(sizes)):continue
        for reorders in product(*(permutations(range(sizes[i])) for i in p)):
            sig=[]
            for x,y in PAIRS:
                a,b=p[x],p[y];rel=graph[PAIRS.index(tuple(sorted((a,b))))]
                sig.append("".join("1" if ((i,j) if a<b else (j,i)) in rel else "0" for i in reorders[x] for j in reorders[y]))
            candidate=(ns,tuple(sig))
            if best is None or candidate<best:best=candidate
    return best
def decode(g):return tuple(frozenset(map(tuple,rel)) for rel in g)
def encode(g):return [[list(x) for x in sorted(rel)] for rel in g]
def edits(g,sizes,kind):
    for k,rel in enumerate(g):
        i,j=PAIRS[k];all_edges=set(product(range(sizes[i]),range(sizes[j])))
        if kind=="switch":
            for (a,b),(c,d) in combinations(sorted(rel),2):
                if a!=c and b!=d and (a,d) not in rel and (c,b) not in rel:
                    h=list(g);h[k]=rel-{(a,b),(c,d)}|{(a,d),(c,b)}
                    yield tuple(h),k
        else:
            for x in sorted(rel):
                for y in sorted(all_edges-rel):
                    h=list(g);h[k]=rel-{x}|{y}
                    yield tuple(h),k
