"""Finite text inverse and independent fair-coin/wheel enumeration."""
from fractions import Fraction as F
from itertools import product
from functools import lru_cache
import re,string
from build import load,RULE,MODELS,ACCURACIES,CODES,TIMES
ST,FORMS=load();CONTEXT={v["context"]:(g,l) for (g,l),v in ST.items()}
def extract(pattern,line,patterns):
    regex=""
    for lit,k,_,_ in string.Formatter().parse(pattern):
        regex+=re.escape(lit)
        if k is not None:regex+=f"(?P<{k}>{patterns[k]})"
    m=re.fullmatch(regex,line)
    if not m:raise ValueError("grammar")
    return m.groupdict()
@lru_cache(None)
def wheel(signs,part,r):
    # Enumerate equally likely outcomes of each block, including shared-mode bit.
    lh=[]
    for h in (0,1):
        w=F(1)
        for b in (() if part=="none" else part.split("|")):
            n=len(b);hits=0;total=0
            for mode,*sectors in product(range(2),*(range(r.denominator),)*n):
                vals=[h if x<r.numerator else 1-h for x in sectors]
                if mode==0:vals=[vals[0]]*n
                total+=1;hits+=all(v==signs[CODES.index(c)] for c,v in zip(b,vals))
            w*=F(hits,total)
        lh.append(w)
    return lh[1]/sum(lh)
def oracle(signs,models,r):
    active={c for c,x in zip(CODES,signs) if x is not None}
    parts=set()
    for p in models:
        blocks=[set(b)&active for b in p.split("|")];p="|".join(sorted("".join(sorted(b)) for b in blocks if b)) or "none";parts.add(p)
    ps=[wheel(tuple(signs),p,r) for p in parts];trace=",".join(c+("+" if x else "-") for c,x in zip(CODES,signs) if x is not None) or "none"
    return " ".join((trace,";".join(sorted(parts)),*(f"{q.numerator}/{q.denominator}" for q in (r,min(ps),max(ps)))))
def inverse(prompt):
    ctx,rule,cal,model,*rest=prompt.splitlines();g,l=CONTEXT[ctx];s=ST[g,l];f=FORMS[s["form"],l]
    if rule!=RULE[l] or len(rest)!=5 or rest[-1]!=f["question"]:raise ValueError("fixed lines")
    r=F(extract(f["accuracy"],cal,{"r":r"[1-9]\d*/[1-9]\d*"})["r"])
    if r not in ACCURACIES:raise ValueError("accuracy")
    m=extract(f["models"],model,{"models":r".+"})["models"];parts=[]
    for option in m.split(" / "):
        blocks=[]
        for b in option.split(" and " if l=="en" else " та "):
            z=re.fullmatch(r"\[([ABC](?:, [ABC])*)\]",b)
            if not z:raise ValueError("blocks")
            blocks.append(z[1].replace(", ",""))
        if sorted("".join(blocks))!=list(CODES):raise ValueError("partition")
        parts.append("|".join(blocks))
    if tuple(parts) not in MODELS:raise ValueError("alternatives")
    signs=[]
    for i,line in enumerate(rest[:3]):
        v=extract(f["record"],line,{"time":r"\d\d:\d\d","code":r"[ABC]","name":r"[^»]+","sign":".+"})
        if (v["time"],v["code"],v["name"])!=(TIMES[i],CODES[i],s["names"][i]):raise ValueError("original identity")
        signs.append({f["positive"]:1,f["negative"]:0,f["missing"]:None}[v["sign"]])
    copy=rest[3]!=f["no_copy"]
    if copy:
        v=extract(f["copy"],rest[3],{"relay":r"[^»]+","code":r"[ABC]","name":r"[^»]+","sign":".+"})
        i=CODES.index(s["copy"])
        if (v["relay"],v["code"],v["name"])!=(s["names"][3],s["copy"],s["names"][i]) or {f["positive"]:1,f["negative"]:0,f["missing"]:None}[v["sign"]]!=signs[i]:raise ValueError("copy")
    return dict(group_id=g,language=l,split=s["split"],template=s["form"],signs=list(signs),model=MODELS.index(tuple(parts)),reliability=ACCURACIES.index(r),copy=int(copy),answer=oracle(signs,parts,r))
