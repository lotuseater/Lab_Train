"""Finite text parser, independent case classification and reference arithmetic."""
import re,string
from build import load,RULE
ST,FORMS=load();CONTEXT={s["context"]:(g,l) for (g,l),s in ST.items()}
def extract(pattern,line,patterns):
    regex=""
    for lit,k,_,_ in string.Formatter().parse(pattern):
        regex+=re.escape(lit)
        if k is not None:regex+=f"(?P<{k}>{patterns[k]})"
    m=re.fullmatch(regex,line)
    if not m:raise ValueError("grammar")
    return m.groupdict()
def kind(p,q):
    if p is None:
        if q is None:return 11
        if q==0:return 9
        raise ValueError("unlisted")
    if q is None:
        if p>0:return 10
        raise ValueError("unlisted")
    if p==q:return 0 if p>0 else 1 if p<0 else 2
    if p==0 and q>0:return 3
    if q==0 and p>0:return 4
    if p==-q:return 5 if p>0 else 6
    if p>0 and q>0:return 7
    if p<0 and q<0:return 8
    raise ValueError("unlisted")
def oracle(op,p,q):
    if p is None or q is None:return None
    if op=="+":return p+q
    if op=="-":return p+(-q)
    if op=="*":return sum(p if q>=0 else -p for _ in range(abs(q)))
    raise ValueError("op")
def inverse(prompt):
    ctx,rule,a,b,query=prompt.splitlines();g,l=CONTEXT[ctx];s=ST[g,l];f=FORMS[s["form"],l];names=s["names"]
    if rule!=RULE[l]:raise ValueError("rule")
    tok=r"-?(?:0|[1-9][0-9]{0,3})|"+re.escape(f["missing"])
    got={};texts={}
    for line in (a,b):
        m=extract(f["card"],line,{"name":r"[^»]+","p":tok,"q":tok});n=m["name"]
        if n not in names or n in got:raise ValueError("source")
        got[n]=tuple(None if m[k]==f["missing"] else int(m[k]) for k in ("p","q"));texts[n]=line
    if tuple(got)!=(names if f["order"]=="AB" else names[::-1]):raise ValueError("order")
    m=extract(f["question"],query,{"target":r"[^»]+","foil":r"[^»]+","expr":r"[PQ] [*+-] [PQ]"});t=names.index(m["target"])
    if m["foil"]!=names[1-t]:raise ValueError("foil")
    x,op,y=m["expr"].split()
    if x==y:raise ValueError("operand order")
    o=int(x=="Q");v=got[names[t]][::-1] if o else got[names[t]];vals=[list(got[n]) for n in names];p,q=v
    # Redact entire target card line, not just numeric tokens: missingness words also removed.
    redacted="\n".join([ctx,rule,*["[TARGET CARD REDACTED]" if line==texts[names[t]] else line for line in (a,b)],query])
    return dict(group_id=g,language=l,split=s["split"],template=s["form"],target=t,orientation=o,op=op,case_a=kind(*vals[0]),case_b=kind(*vals[1]),values=vals,selected=list(v),answer=" ".join("?" if x is None else str(x) for x in (p,q,oracle(op,p,q)))),redacted
