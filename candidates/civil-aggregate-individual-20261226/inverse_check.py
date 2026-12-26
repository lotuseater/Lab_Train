"""Separate template decoder; exhaustive roster possibilities, no build.evidence."""
from itertools import product
from build import ROOTS,SIGNS,SCOPES,COUNTS,INSTRUCTIONS
def one(xs):
    xs=list(xs)
    if len(xs)!=1:raise ValueError("ambiguous rendered message")
    return xs[0]
def check(r,f):
    l=r["language"];lines=r["prompt"].splitlines()
    letters=("А","Б","Г") if l=="uk" else ROOTS
    if len(lines)!=9 or lines[0]!=f["context"] or lines[2]!="; ".join(f"{k} — {x}" for k,x in zip(letters,f["authors"]))+"." or lines[7]!=f["questions"][r["wording"]] or lines[8]!=INSTRUCTIONS[l]:raise ValueError("context")
    attr=one(i for i,v in enumerate(f["attributes"]) if lines[1]==v)
    a,b=[one(s for s in SIGNS if t.format(v=f["clauses"][s])==line) for t,line in zip(f["direct"],lines[3:5])]
    scope,c=one((scope,n) for scope,n in product(SCOPES,COUNTS) if f["aggregate"][SCOPES.index(scope)].format(n=n)==lines[5])
    relay=one(n for n in COUNTS if f["relay"].format(n=n)==lines[6])
    if (attr,[a,b],scope,c,relay)!=(r["attribute"],r["direct_signs"],r["scope"],r["aggregate_count"],c):raise ValueError("decoded metadata")
    # Exhaust all assignments of four binary entries (target at position 0 if
    # included, else independently enumerate its bit as the fifth entry).
    bits=[v[0] if scope=="included" else v[4] for v in product((0,1),repeat=4 if scope=="included" else 5) if sum(v[:4])==c]
    values=set(bits)
    impl="positive" if values=={1} else "negative" if values=={0} else "undetermined"
    signs={"A":a,"B":b,"G":{"positive":"p","negative":"n","undetermined":"u"}[impl]}
    p=[k for k in ROOTS if signs[k]=="p"];n=[k for k in ROOTS if signs[k]=="n"]
    table={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}
    gold=(impl,table[bool(p),bool(n)],p,n)
    if gold!=(r["aggregate_implication"],r["label"],r["for_roots"],r["against_roots"]):raise ValueError("gold mismatch")
    return True
