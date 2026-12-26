"""Finite text parser + independent arithmetic oracle; no answer metadata as input."""
import re,string
from build import load,RULE
ST,FORMS=load()
CONTEXT={s["context"]:(g,l) for (g,l),s in ST.items()}
def parse(pattern,line,patterns):
    p=""
    for lit,k,_,_ in string.Formatter().parse(pattern):
        p+=re.escape(lit)
        if k is not None:p+=f"(?P<{k}>{patterns[k]})"
    m=re.fullmatch(p,line)
    if m is None:raise ValueError("invalid grammar")
    return m.groupdict()
def oracle(op,p,q):
    if p is None or q is None:return None
    if op=="+":return p+q
    if op=="-":return p+(-q)
    if op=="*":return sum([p]*abs(q))*(1 if q>=0 else -1)
    raise ValueError("invalid operation")
def inverse(text):
    ctx,rule,a,b,question=text.splitlines();g,l=CONTEXT[ctx];s=ST[g,l];f=FORMS[s["form"],l];names=s["names"]
    if rule!=RULE[l]:raise ValueError("invalid rule")
    token=r"-?(?:0|[1-9][0-9]{0,3})|"+re.escape(f["missing"])
    got={}
    for line in (a,b):
        m=parse(f["card"],line,{"name":r"[^»]+","p":token,"q":token})
        if m["name"] not in names or m["name"] in got:raise ValueError("foreign/duplicate card")
        got[m["name"]]=tuple(None if m[k]==f["missing"] else int(m[k]) for k in ("p","q"))
    if tuple(got)!=(names if f["order"]=="AB" else names[::-1]):raise ValueError("bad line order")
    q=parse(f["query"],question,{"target":r"[^»]+","foil":r"[^»]+","expr":r"[PQ] [*+-] [PQ]"})
    if q["target"] not in names or q["foil"]!=names[1-names.index(q["target"])]:raise ValueError("bad query")
    x,op,y=q["expr"].split()
    if x==y:raise ValueError("operand order")
    vals=tuple(got[n] for n in names);v=dict(zip(("P","Q"),got[q["target"]]))
    selected=(v[x],v[y]);result=oracle(op,*selected)
    return dict(group_id=g,language=l,split=s["split"],template=s["form"],target=names.index(q["target"]),orientation=int(x=="Q"),op=op,
                values=vals,selected=selected,answer=" ".join("?" if x is None else str(x) for x in (*selected,result)))
