"""Independent join of actual rendered pair records; not a general NLP parser."""
import re
from itertools import product
from score import inferred,sufficient
CODE=r"[A-Z][0-9]{2}"
def decode(row):
    lines=row["prompt"].splitlines()
    if len(lines)!=11:raise ValueError("line count")
    slots=[set(re.findall(CODE,line)) for line in lines[2:5]]
    if any(not s for s in slots):raise ValueError("slot candidates")
    rel={}
    for line in lines[5:8]:
        m=re.search(r"([123])[,→]([123]):",line)
        if m is None:raise ValueError("pair header")
        i,j=(int(x)-1 for x in m.groups())
        ps=set(re.findall(r"\(("+CODE+"), ("+CODE+r")\)",line))
        if not ps or (i,j) in rel or any(x not in slots[i] or y not in slots[j] for x,y in ps):raise ValueError("pair record")
        rel[i,j]=ps
    if set(rel)!={(0,1),(0,2),(1,2)}:raise ValueError("pair set")
    fixed=re.findall(CODE,lines[8])
    if len(fixed)!=1:raise ValueError("fixed")
    update=lines[9];bound={}
    if update.startswith(("За оригіналом уточнено:","Checked against the original:","Оригінал підтверджує:","The original confirms:")):
        for i,v in re.findall(r"([123]) = ("+CODE+r")",update):
            k=int(i)-1
            if k in bound or v not in slots[k]:raise ValueError("updated position")
            bound[k]=v
        if not bound:raise ValueError("empty update")
    elif not update.startswith(("Інших підтверджених","No further verified","Додаткового звірення","No additional code","Відвідувач без доступу","A visitor who","Читач висловив","A reader suggests")):
        raise ValueError("unknown source form")
    # Join the actual 1,2 and 2,3 pair sets on their shared code; then
    # intersect with the independently supplied 1,3 relation.
    triples=set()
    for a,b in rel[0,1]:
        for bb,c in rel[1,2]:
            if bb==b and (a,c) in rel[0,2]:
                p=(a,b,c)
                if all(p[i]==x for i,x in bound.items()):triples.add(p)
    return tuple(sorted(triples)),fixed[0]
def inverse(r):
    p,f=decode(r)
    if r["task"]=="alternatives":return [list(x) for x in p]
    if r["task"]=="certain":return {**inferred(p),"fixed":f}
    if r["task"]=="clarify":return list(sufficient(p))
    raise ValueError("task")
