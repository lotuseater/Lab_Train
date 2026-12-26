"""Template-aware inverse from exact rendered records; independent arithmetic."""
from build import load,RULE
import re
STORIES,FORMS=load()
BY_CONTEXT={s["context"]:s for s in STORIES.values()}
PAIR=re.compile(r"P=(-?[0-9]+); Q=(-?[0-9]+)")
BOOK=re.compile(r"«([^»]+)»")
TIME=re.compile(r"\b\d\d:\d\d\b")
def inverse(prompt):
    lines=prompt.splitlines()
    if len(lines) not in (7,8) or lines[0] not in BY_CONTEXT:raise ValueError("context")
    s=BY_CONTEXT[lines[0]];l=s["lang"]
    if lines[1]!=RULE[l]:raise ValueError("rule")
    old={};signed=None;draft=None;copy=None
    for line in lines[2:-1]:
        times=TIME.findall(line);books=BOOK.findall(line)
        if len(times)!=1:raise ValueError("timestamp")
        time=times[0]
        if time=="12:00":
            if copy is not None or books!=s["titles"] or not any(n in line for n in s["names"][2]):raise ValueError("copy source/scope")
            copy=tuple(tuple(map(int,v)) for v in PAIR.findall(line))
            if len(copy)!=2:raise ValueError("copy values")
            continue
        if len(books)!=1 or books[0] not in s["titles"]:raise ValueError("scope")
        scope=s["titles"].index(books[0])
        if not any(n in line for n in s["names"][scope]):raise ValueError("author")
        if time=="09:00":
            vals=PAIR.findall(line)
            if scope in old or len(vals)!=1:raise ValueError("initial")
            old[scope]=tuple(map(int,vals[0]))
        elif time=="11:00":
            sign="signed correction" if l=="en" else "підписана правка"
            proposal="unapproved draft" if l=="en" else "незатверджена чернетка"
            is_signed=sign in line.casefold();is_draft=proposal in line.casefold()
            if is_signed==is_draft:raise ValueError("role")
            replace=re.findall(r"\b([PQ])=(-?[0-9]+)\b",line)
            withdraw=re.findall(r"\b([PQ]) "+("withdrawn without replacement" if l=="en" else "вилучено без заміни"),line)
            if len(replace)+len(withdraw)!=1:raise ValueError("edit syntax")
            if replace:slot="PQ".index(replace[0][0]);value=int(replace[0][1])
            else:slot="PQ".index(withdraw[0]);value=None
            r=(scope,slot,value)
            if is_signed:
                if signed is not None:raise ValueError("duplicate signed")
                signed=r
            else:
                if draft is not None:raise ValueError("duplicate draft")
                draft=r
        else:raise ValueError("foreign time")
    if set(old)!={0,1} or signed is None or draft is None or signed[0]==draft[0] or signed[1:]!=draft[1:]:
        raise ValueError("record mismatch")
    if copy is not None and copy!=(old[0],old[1]):raise ValueError("copy not initial")
    query=lines[-1];books=BOOK.findall(query);times=TIME.findall(query)
    if len(books)!=2 or set(books)!=set(s["titles"]) or len(times)!=1 or times[0] not in ("09:00","12:30"):
        raise ValueError("query binding")
    scope=s["titles"].index(books[0]);time="early" if times[0]=="09:00" else "current"
    expressions=[k for k,expr in (("add","P + Q"),("sub","P - Q"),("mul","P * Q")) if expr in query]
    if len(expressions)>1 or (expressions and expressions[0]!=s["op"]):raise ValueError("query operation")
    task="compute" if expressions else "select"
    vals=list(old[scope]);owner,slot,value=signed
    if time=="current" and owner==scope:vals[slot]=value
    x,y=vals
    if task=="select":ans=" ".join("?" if v is None else str(v) for v in vals)
    elif x is None or y is None:ans="?"
    elif expressions[0]=="add":ans=str(sum(vals))
    elif expressions[0]=="sub":ans=str(sum((x,-y)))
    else:ans=str(sum([x]*abs(y))*(1 if y>=0 else -1))
    diff=[k for k,v in s["nums"].items() if v[:4]==old[0]+old[1] and (value is None or value==v[4])]
    if len(diff)!=1:raise ValueError("numeric regime")
    return dict(group_id=s["gid"],language=l,operation=s["op"],difficulty=diff[0],owner=owner,slot=slot,
                edit="withdraw" if value is None else "replace",scope=scope,time=time,copy=copy is not None,
                task=task,selected=vals,answer=ans)
