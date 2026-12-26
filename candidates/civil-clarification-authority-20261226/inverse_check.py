"""Inverse actual clause interpretation and enumeration of joint assignments."""
from build import SCOPES,REFS,POL,SIGNS,INSTRUCTIONS,vals,first,direct,choice
def one(xs):
    xs=list(xs)
    if len(xs)!=1:raise ValueError("ambiguous line")
    return xs[0]
def check(r,st,f):
    l=r["language"];ls=r["prompt"].splitlines()
    if len(ls)!=9 or ls[0]!=st["context"].format(**vals(st)) or ls[1]!=f"X — {st['codes']['X']}; Y — {st['codes']['Y']}." or ls[7]!=f["query"].format(**vals(st)) or ls[8]!=INSTRUCTIONS[l]:raise ValueError("context")
    a=one(s for s in POL if first(st,f,s)==ls[2])
    bs=[one(s for s in SIGNS if direct(st,f,k,s)==ls[i]) for i,k in enumerate(SCOPES,3)]
    guess=one(k for k in SCOPES if choice(st,f,"guess",k)==ls[5])
    ref=one(k for k in REFS if choice(st,f,"clarify",k)==ls[6])
    states={};poss=SCOPES if ref=="U" else (ref,)
    # Enumerate complete one-hot bindings; intersect scoped root sets for certain attribution.
    def state(p,n):return dict(label={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(p),bool(n)],for_roots=sorted(p),against_roots=sorted(n))
    for k in poss:
        by={x:{"p":set(),"n":set()} for x in SCOPES}
        for x,b in zip(SCOPES,bs):
            if b!="u":by[x][b].add("B")
        by[k][a].add("A");states[k]={x:state(by[x]["p"],by[x]["n"]) for x in SCOPES}
    sure={}
    for x in SCOPES:
        p=set.intersection(*(set(states[k][x]["for_roots"]) for k in poss));n=set.intersection(*(set(states[k][x]["against_roots"]) for k in poss));sure[x]=state(p,n)
    if (a,bs,guess,ref,sure,states)!=(r["a_sign"],r["b_signs"],r["guess"],r["scope"],r["certain"],r["alternatives"]):raise ValueError("gold mismatch")
    return True
