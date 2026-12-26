"""Derive results from rendered slots, independent of the generator's replay.
This verifies authored templates, not unrestricted language understanding.
"""
import re
from string import Formatter

def bind(template,text,slots):
    parts=[]
    for literal,field,fmt,conv in Formatter().parse(template):
        parts.append(re.escape(literal))
        if field is not None:
            if fmt or conv:raise ValueError(field)
            parts.append(f"(?P<{field}>"+ "|".join(map(re.escape,slots[field]))+")")
    match=re.fullmatch("".join(parts),text)
    if not match:raise ValueError("template mismatch")
    return match.groupdict()

def check(row,fields):
    ids=fields[:3]
    names=("А","Б","В") if row["language"]=="uk" else ("A","B","C")
    lines=row["prompt"].splitlines()
    if len(lines)!=9 or lines[0]!=fields[3] or lines[5]!=fields[7]:raise ValueError("context/relay")
    sign={}
    for i,(root,name,t) in enumerate(zip("ABC",names,("09:00","09:15","09:30"))):
        prefix=t+" "+name+": "
        line=lines[2+i]
        if not line.startswith(prefix):raise ValueError("original time")
        d=bind(fields[4+i],line[len(prefix):],{k:ids for k in "pnu"})
        if sorted(d.values())!=sorted(ids):raise ValueError("not a permutation")
        sign[root]={v:k for k,v in d.items()}
    corrections=[]
    for index,root,t,keys in ((6,0,"11:00",("w","k1","k2")),(7,1,"12:00",("x","y","z"))):
        prefix=t+" "+names[root]+": "
        if not lines[index].startswith(prefix):raise ValueError("correction time")
        d=bind(fields[8+root],lines[index][len(prefix):],{k:ids for k in keys})
        if sorted(d.values())!=sorted(ids):raise ValueError("invalid scope")
        corrections.append(d)
    question=None
    for i in (10,11):
        try:question=bind(fields[i],lines[8],{"t":("10:00","13:00"),"q":ids})
        except ValueError:pass
    if not question:raise ValueError("question")
    q=question["q"];t=question["t"]
    a=sign["A"][q];b=sign["B"][q];c=sign["C"][q]
    if t=="13:00":
        if q==corrections[0]["w"]:a="u"
        x,y=corrections[1]["x"],corrections[1]["y"]
        if q==x:b=sign["B"][y]
        elif q==y:b=sign["B"][x]
    roots_for=[r for r,s in zip("ABC",(a,b,c)) if s=="p"]
    roots_against=[r for r,s in zip("ABC",(a,b,c)) if s=="n"]
    table={(False,False):"unknown",(True,False):"supported",(False,True):"refuted",(True,True):"conflicting"}
    label=table[bool(roots_for),bool(roots_against)]
    origin_times=[r for r,v in zip("ABC",("09:00","09:15","09:30")) if v in lines[5]]
    expected=(label,len(roots_for),len(roots_against),roots_for,roots_against,t,origin_times[0])
    got=tuple(row[k] for k in ("label","support_count","against_count","support_roots","against_roots","cutoff","relay_root"))
    if expected!=got:raise ValueError((row["id"],expected,got))
    return expected
