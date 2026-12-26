"""Read finite rendered grammar, then count equally likely wheel draws independently."""
from fractions import Fraction
from itertools import product
from build import load,RULE,TIMES,answer
import re,string
STORIES,FORMS=load()
BY_CONTEXT={v["context"]:(g,l) for (g,l),v in STORIES.items()}
def extract(pattern,text,formats):
    s=""
    for lit,k,_,_ in string.Formatter().parse(pattern):
        s+=re.escape(lit)
        if k is not None:s+=f"(?P<{k}>{formats[k]})"
    m=re.fullmatch(s,text)
    return m.groupdict() if m else None
def wheel_counts(a,b,r,shared,h):
    n,d=r.numerator,r.denominator
    # Uniform integers yield correct readings for first n sectors, condition on h.
    possible=[]
    for mode,x,y in product(range(2),range(d),range(d)):
        A=h if x<n else 1-h
        B=A if (shared and mode==0) else (h if y<n else 1-h)
        possible.append((A,B)==(a,b))
    return Fraction(sum(possible),len(possible))
def oracle(signs,r,s,shared):
    nums=[]
    for h in (0,1):
        l=wheel_counts(signs[0],signs[1],r,shared,h)
        if signs[2] is not None:
            sectors=[h if k<s.numerator else 1-h for k in range(s.denominator)]
            l*=Fraction(sectors.count(signs[2]),len(sectors))
        nums.append(l)
    return nums[1]/sum(nums),sum(nums)/2
def inverse(prompt):
    ctx,rule,cal,cluster,*rest=prompt.splitlines()
    g,l=BY_CONTEXT[ctx];st=STORIES[g,l];f=FORMS[st["form"],l];names=st["names"]
    if rule!=RULE[l] or len(rest)!=5 or rest[-1]!=f["question"]:raise ValueError("invalid fixed lines")
    v=extract(f["cal"],cal,{"r":r"[1-9]\d*/[1-9]\d*","s":r"[1-9]\d*/[1-9]\d*"})
    if v is None:raise ValueError("invalid calibration")
    r,s=Fraction(v["r"]),Fraction(v["s"])
    if {r,s}!={Fraction(3,4),Fraction(2,3)}:raise ValueError("invalid reliabilities")
    if cluster not in (f["ind"],f["shared"]):raise ValueError("invalid batch")
    shared=cluster==f["shared"];signs=[]
    for i,line in enumerate(rest[:3]):
        if line==f["absent"].format(at=TIMES[i],name=names[i]):
            if i!=2:raise ValueError("missing initial reading")
            signs.append(None);continue
        val=extract(f["present"],line,{"at":r"\d\d:\d\d","name":"[^»]+","sign":".+"})
        if val is None:raise ValueError("invalid reading")
        if val["at"]!=TIMES[i] or val["name"]!=names[i] or val["sign"] not in (f["pos"],f["neg"]):raise ValueError("invalid original")
        signs.append(int(val["sign"]==f["pos"]))
    copies=[i for i in range(2) if rest[3]==f["copy"].format(relay=names[3],name=names[i],body=rest[i])]
    if rest[3]==f["no_copy"]:copy=-1
    elif len(copies)==1:copy=copies[0]
    else:raise ValueError("non-exact or foreign copy")
    p,w=oracle(signs,r,s,shared);n=sum(x is not None for x in signs)
    return dict(group_id=g,language=l,template=st["form"],split=st["split"],a=signs[0],b=signs[1],c=signs[2],shared=shared,swap=int(r==Fraction(2,3)),copy=copy,answer=answer(n,n-int(shared),p),weight=f"{w.numerator}/{w.denominator}")
