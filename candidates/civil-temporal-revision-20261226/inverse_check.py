"""Separate slot parser; derive final snapshot evidence after all reports."""
import re
from build import INSTRUCTIONS,MODES
def decode(template,text,clauses):
    before,after=template.split("{v}")
    m=re.fullmatch(re.escape(before)+"("+"|".join(re.escape(v) for v in clauses.values())+")"+re.escape(after),text)
    if not m:raise ValueError("message not recognized")
    return next(k for k,v in clauses.items() if v==m[1])
def check(r,f):
    lines=r["prompt"].splitlines()
    if len(lines)!=8 or lines[0]!=f["context"] or lines[-1]!=INSTRUCTIONS[r["language"]]:raise ValueError("frame")
    c=f["clauses"]
    a=decode(f["early"][0],lines[1],c)
    b0=decode(f["early"][1],lines[2],c)
    b1=decode(f["lateB"],lines[4],c)
    copied=decode(f["relay"],lines[5],c)
    if copied!=a:raise ValueError("relay content")
    matches=[]
    for i,template in enumerate(f["updates"]):
        try:matches.append((i,decode(template,lines[3],c)))
        except ValueError:pass
    if len(matches)!=1:raise ValueError("update interpretation")
    i,rev=matches[0]
    if (a,rev) not in (("p","n"),("n","p")):raise ValueError("counterfactual sign")
    q=f["questions"].index(lines[6])
    states=[{"A":a,"B":b0},{"B":b1}]
    if i==0:states[0]["A"]=rev
    else:states[1]["A"]=rev
    out=[]
    for m in states:
        roots={v:sorted(k for k,x in m.items() if x==v) for v in ("p","n")}
        label={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(roots["p"]),bool(roots["n"])]
        out.append(dict(label=label,for_roots=roots["p"],against_roots=roots["n"]))
    labels={s["label"] for s in out}
    comparable=labels<={"supported","refuted"}
    relation=("same_polarity" if len(labels)==1 else "opposed") if comparable else "inconclusive"
    derived=(MODES[i],out[0],out[1],relation,q,[a,b0,b1])
    if derived!=tuple(r[k] for k in ("update_type","early","late","comparison","question","signs")):raise ValueError((r["id"],derived))
    return derived
