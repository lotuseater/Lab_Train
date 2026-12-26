"""Decode author codes and correction scope from rendered templates independently."""
import re
from string import Formatter

def pattern(template,slots):
    parts=[]
    for literal,key,fmt,conv in Formatter().parse(template):
        parts.append(re.escape(literal))
        if key is not None:
            if fmt or conv:raise ValueError("slot")
            parts.append(f"(?P<{key}>"+ "|".join(map(re.escape,slots[key]))+")")
    return "".join(parts)

def check(row,f):
    domain,n,swap,start,correction,end,context,p,neg,u,relay,amendment,question,principle=f
    n=int(n);lang=row["language"];lines=row["prompt"].splitlines()
    if len(lines)!=n+6 or lines[0]!=context:raise ValueError("frame")
    initial=(f"{start} — час надходження початкових записів:" if lang=="uk" else f"{start} — initial records received:")
    if lines[1]!=initial:raise ValueError("initial time")
    signed={}
    for i,line in enumerate(lines[2:2+n],1):
        prefix=f"Запис {i}, код автора " if lang=="uk" else f"Record {i}, author code "
        if not line.startswith(prefix):raise ValueError("record")
        r,phrase=line[len(prefix):].split(": ",1)
        if r not in set("ABCD"[:n]) or r in signed:raise ValueError("root")
        mapping={p:"p",neg:"n",u:"u"}
        if len(mapping)!=3 or phrase not in mapping:raise ValueError("observation")
        signed[r]=mapping[phrase]
    if sorted(signed)!=list("ABCD"[:n]):raise ValueError("missing root")
    initial_signs=list(signed.values())
    aprefix=f"{correction} — виправлення реєстру: " if lang=="uk" else f"{correction} — register correction: "
    if not lines[3+n].startswith(aprefix):raise ValueError("amendment time")
    m=re.fullmatch(pattern(amendment,{"x":list(signed),"y":list(signed)}),lines[3+n][len(aprefix):])
    if not m or m["x"]==m["y"]:raise ValueError("amendment")
    x,y=m["x"],m["y"]
    if lines[2+n]!=relay.format(x=x,y=y):raise ValueError("relay")
    q=re.fullmatch(pattern(question,{"t":[start,end]}),lines[4+n])
    if not q:raise ValueError("query")
    late=q["t"]==end
    if late:
        # For each original entry find the current author code.
        credited={x:y,y:x}
        signed={credited.get(k,k):v for k,v in signed.items()}
    support=sorted(k for k,v in signed.items() if v=="p")
    oppose=sorted(k for k,v in signed.items() if v=="n")
    label={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}[bool(support),bool(oppose)]
    derived=(label,support,oppose,len(support),len(oppose),q["t"],late,x+y,initial_signs,n)
    keys=("label","support_roots","against_roots","support_count","against_count","cutoff","late","swap","initial_signs","nprimary")
    if derived!=tuple(row[k] for k in keys):raise ValueError((row["id"],derived))
    return derived
