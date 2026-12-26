"""Recover rendered record content/owner, replay a record ledger rather than forward conditional."""
from itertools import product
from build import POL,SIGNS,OWNERS,INSTRUCTIONS,direct,relay,copy,edit
def one(xs):
    xs=list(xs)
    if len(xs)!=1:raise ValueError("ambiguous rendered line")
    return xs[0]
def check(r,st,f):
    l=r["language"];ls=r["prompt"].splitlines()
    if len(ls)!=9 or ls[0]!=st["context"] or ls[1]!="; ".join(f"{k} — {n['nom']}" for k,n in zip(("A","B","C","D"),st["names"]))+"." or ls[7]!=f["query"].format(p=st["claims"]["p"]) or ls[8]!=INSTRUCTIONS[l]:raise ValueError("context")
    a=one(s for s in POL if direct(st,f,"A",s)==ls[2]);b=one(s for s in SIGNS if direct(st,f,"B",s)==ls[3]);c=one(s for s in POL if relay(st,f,s)==ls[4])
    owner,rev=one((k,s) for k,s in product(OWNERS,SIGNS) if edit(st,f,r["form"],k,s)==ls[5])
    orig_copy=one(s for s in POL if copy(st,f,s)==ls[6])
    if orig_copy!=c:raise ValueError("copy changed")
    ledger={"A":[a],"B":[b],"C":[c]};ledger[owner].append(rev)
    active={k:v[-1] for k,v in ledger.items()}
    # Compare sets of asserted polarity, not the generator's relation function.
    bits={"p":{1},"n":{0},"u":set()}
    def compare(x,y):
        xx,yy=bits[x],bits[y]
        if not xx:return "withdrawn"
        if not yy:return "no_current_finding"
        return "matches" if xx&yy else "opposes"
    pos=[k for k in ("A","B") if 1 in bits[active[k]]];neg=[k for k in ("A","B") if 0 in bits[active[k]]]
    label={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(pos),bool(neg)]
    got=(a,b,c,rev,owner,active["A"],active["C"],compare(active["C"],a),compare(active["C"],active["A"]),label,pos,neg)
    if got!=tuple(r[k] for k in ("initial_A","initial_B","initial_C","revision","owner","current_A","current_C","quote_original","quote_current","label","for_roots","against_roots")):raise ValueError("gold mismatch")
    return True
