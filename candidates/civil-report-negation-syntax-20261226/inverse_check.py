"""Parse the two actual assert/nonassert clauses, not the forward sign label."""
from build import ROOTS,POL,INSTRUCTIONS,question
def check(r,st,f):
    l=r["language"];lines=r["prompt"].splitlines()
    if len(lines)!=7 or lines[0]!=st["context"] or lines[1]!="; ".join(f"{k} — {n['nom']}" for k,n in zip(ROOTS,st["names"]))+"." or lines[4]!=st["relay"] or lines[6]!=INSTRUCTIONS[l]:raise ValueError("context")
    qs=[p for p in POL if question(l,st["claims"][p])==lines[5]]
    if len(qs)!=1:raise ValueError("query")
    q=qs[0];by={};actual_order=[]
    for line in lines[2:4]:
        root,sep,body=line.partition(": ")
        if not sep or root not in ROOTS or root in by:raise ValueError("root")
        actual_order.append(root)
        n=st["names"][ROOTS.index(root)];remaining=body;acts={}
        for p in f["order"]:
            cand=[]
            for k in ("yes","no"):
                clause=f[k].format(**n,c=st["claims"][p])
                if remaining==clause or remaining.startswith(clause+" "):cand.append((k,clause))
            if len(cand)!=1:raise ValueError("act clause")
            k,c=cand[0];acts[p]=k=="yes";remaining=remaining[len(c):].lstrip()
        if remaining or sum(acts.values())>1:raise ValueError("not a permitted report")
        by[root]=acts
    pos=[];neg=[];u=[];signs=[]
    opp="n" if q=="p" else "p"
    for k in ROOTS:
        if by[k][q]:pos.append(k);signs.append(q)
        elif by[k][opp]:neg.append(k);signs.append(opp)
        else:u.append(k);signs.append("u")
    label={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(pos),bool(neg)]
    if (pos,neg,u,label,signs,q,int(actual_order[0]=="B"))!=(r["for_roots"],r["against_roots"],r["unresolved_roots"],r["label"],r["signs"],r["query_sign"],r["order"]):raise ValueError("inversion mismatch")
    return True
