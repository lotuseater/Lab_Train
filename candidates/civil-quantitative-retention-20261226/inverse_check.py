"""Template-aware reconstruction from rendered prose, independent arithmetic oracle."""
import re
from string import Formatter
from build import load,format_answer

def inverse(row,stories):
    s=stories[row["group_id"]]
    t,q=s["texts"][row["language"]]
    # Only the context is read; match the complete literal wording and each slot.
    pattern="".join(re.escape(lit)+(f"(?P<{field}>[0-9]+)" if field else "")
                    for lit,field,_,_ in Formatter().parse(t))
    ctx,question=row["prompt"].split("\n",1)
    m=re.fullmatch(pattern,ctx)
    if not m or not question.startswith(q+" "):raise ValueError("rendered text mismatch")
    vals=m.groupdict();a,b=int(vals["a"]),int(vals["b"])
    c=int(vals.get("c",0));d=int(vals.get("d",0))
    op=s["operation"];par=s["parameter"]
    if op=="boundary":
        x=a in range(b+(par[0]=="o"),c+int(par[1]=="c"))
    elif op=="unitdiff":
        # Independently specify conversion via physical unit exponents.
        scale={"mm":-3,"cm":-2,"m":0,"km":3,"ml":-3,"l":0,"mg":-3,"g":0,"kg":3}
        u,v=par.split(":");x=a*10**(scale[u]-scale[v])-b
    elif op=="pp":x=len(range(min(a,b),max(a,b)))*(1 if b>=a else -1)
    elif op=="relative":x=next(i for i in range(-100,10001) if a*(100+i)==100*b)
    elif op=="rate":x=next(i for i in range(a+1) if i*b==a)
    elif op=="ceil":x=next(i for i in range(1,a+1) if i*b>=a)
    elif op=="mean":
        sample=[b]*a+[d]*c
        quotient,remainder=divmod(sum(sample),len(sample))
        if remainder:raise ValueError("nonintegral mean")
        x=quotient
    elif op=="overlap":x=len(set(range(a,b)) & set(range(c,d)))
    else:raise ValueError(op)
    return format_answer(x,row["language"])
