"""Directed immediate-neighbour compatibility graphs on 4–5 anonymous records."""
from itertools import permutations
from functools import lru_cache

def edges(path):return frozenset(zip(path,path[1:]))
def paths(g,n,anchor=None):
    return tuple(p for p in permutations(range(n)) if edges(p)<=g and (anchor is None or anchor in edges(p)))
@lru_cache(maxsize=None)
def canonical(g,n):
    # Directed graph isomorphism, with and without ignoring anchor choices.
    return n,min("".join("1" if (i,j) in g else "0" for i in p for j in p if i!=j) for p in permutations(range(n)))
def status(ps,q):
    if not ps:return "inconsistent"
    n=sum(q in edges(p) for p in ps)
    return "certain" if n==len(ps) else "excluded" if n==0 else "possible"
def swap_edits(g,n,kind):
    universe={(i,j) for i in range(n) for j in range(n) if i!=j}
    if kind=="switch":
        from itertools import combinations
        for (a,b),(c,d) in combinations(sorted(g),2):
            if a!=c and b!=d and a!=d and c!=b and (a,d) not in g and (c,b) not in g:
                yield g-{(a,b),(c,d)}|{(a,d),(c,b)}
    elif kind=="replace":
        for x in sorted(g):
            for y in sorted(universe-g):yield g-{x}|{y}
    else:raise ValueError(kind)
