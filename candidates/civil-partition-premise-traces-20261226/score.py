"""Exact trace, conditional consistency, posterior interval and paired semantics."""
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import re,json,argparse
from build import MODELS,ACCURACIES,CODES,read_split,SPLITS
from inverse import wheel
BAD=None
def fraction(x):
    if not re.fullmatch(r"[0-9]{1,12}/[1-9][0-9]{0,11}",x):return BAD
    n,d=map(int,x.split("/"));q=F(n,d)
    return q if n<=d and q.numerator==n and q.denominator==d else BAD
def roots(x):
    if x=="none":return (None,None,None)
    if not re.fullmatch(r"[ABC][+-](?:,[ABC][+-])*",x):return BAD
    vals=x.split(",");ks=[v[0] for v in vals]
    if ks!=sorted(set(ks)):return BAD
    d={v[0]:int(v[1]=="+") for v in vals};return tuple(d.get(c) for c in CODES)
def models(x,signs):
    if signs is BAD:return BAD
    active="".join(c for c,z in zip(CODES,signs) if z is not None)
    if not active:return ("none",) if x=="none" else BAD
    layouts=x.split(";")
    if layouts!=sorted(set(layouts)):return BAD
    for p in layouts:
        blocks=p.split("|")
        if blocks!=sorted(blocks) or any(not b or b!="".join(sorted(b)) for b in blocks) or "".join(sorted("".join(blocks)))!=active:return BAD
    return tuple(layouts)
def parse(x):
    if not isinstance(x,str):raise ValueError("nontext")
    w=x.split()
    if len(w)!=5:return (BAD,)*5
    s=roots(w[0]);p=models(w[1],s);r,lo,hi=map(fraction,w[2:])
    if r not in ACCURACIES:r=BAD
    if lo is not BAD and hi is not BAD and lo>hi:lo=hi=BAD
    return s,p,r,lo,hi
def ident(r):return (r["group_id"],r["language"],tuple(r["signs"]),r["model"],r["reliability"],r["copy"])
def evaluate(rs,pred):
    ids={r["id"] for r in rs};ix={ident(r):r for r in rs}
    if len(ids)!=len(rs) or len(ix)!=len(rs) or set(pred)!=ids:raise ValueError("coverage")
    gold={r["id"]:parse(r["answer"]) for r in rs};got={k:parse(v) for k,v in pred.items()};counts=defaultdict(Counter);pairs=defaultdict(Counter)
    for r in rs:
        id=r["id"];g=gold[id];y=got[id];f=tuple(a==b for a,b in zip(g,y));complete=BAD not in y
        trace=all(f[:3]);bounds=all(f[3:]);eligible=complete
        own=False
        if eligible:
            ps=[wheel(y[0],p,y[2]) for p in y[1]];own=(min(ps),max(ps))==y[3:]
        c=Counter(rows=1,valid=int(complete),roots_correct=int(f[0]),partitions_correct=int(f[1]),accuracy_correct=int(f[2]),trace_correct=int(trace),lower_correct=int(f[3]),upper_correct=int(f[4]),bounds_correct=int(bounds),joint=int(trace and bounds),
            trace_wrong_bounds_correct=int(not trace and bounds),trace_correct_bounds_wrong=int(trace and not bounds),conditional_eligible=int(eligible),conditional_consistent=int(own),wrong_trace_consistent=int(not trace and own),
            true_point=int(g[3]==g[4]),true_range=int(g[3]!=g[4]),false_point=int(y[3] is not BAD and y[4] is not BAD and y[3]==y[4] and g[3]!=g[4]),false_range=int(y[3] is not BAD and y[4] is not BAD and y[3]!=y[4] and g[3]==g[4]),
            valid_bounds=int(y[3] is not BAD and y[4] is not BAD),contained_gold=int(y[3] is not BAD and y[4] is not BAD and y[3]<=g[3]<=g[4]<=y[4]))
        for tag in ("all","lang="+r["language"],"group="+r["group_id"],"model_count="+str(len(MODELS[r["model"]])),"represented_count="+str(len(g[1])),"roots="+str(sum(x is not None for x in r["signs"])),"copy="+str(r["copy"])):
            counts[tag].update(c)
        k=ident(r);g0,l,s,m,a,copy=k;edges=[]
        if l=="en":edges.append(("language",(g0,"uk",s,m,a,copy)))
        if not copy:edges.append(("copy",(g0,l,s,m,a,1)))
        if not a:edges.append(("accuracy",(g0,l,s,m,1,copy)))
        if len(MODELS[m])==1:
            for j,models0 in enumerate(MODELS):
                if len(models0)>1 and MODELS[m][0] in models0:edges.append(("model_expand",(g0,l,s,j,a,copy)))
        for i,x in enumerate(s):
            if x is None:
                for z in (0,1):
                    ss=list(s);ss[i]=z;edges.append(("reveal",(g0,l,tuple(ss),m,a,copy)))
            elif x==0:
                ss=list(s);ss[i]=1;edges.append(("sign",(g0,l,tuple(ss),m,a,copy)))
        for tag,key in edges:
            j=ix[key]["id"];h=gold[j];v=got[j];em=tuple(x!=z for x,z in zip(g,h));om=tuple(x!=z for x,z in zip(y,v));valid=BAD not in y+v
            joint=y==g and v==h;bd=y[3:]==g[3:] and v[3:]==h[3:]
            delta=valid and tuple(h[i]-g[i] for i in (3,4))==tuple(v[i]-y[i] for i in (3,4))
            if tag=="model_expand" and not h[3]<=g[3]<=g[4]<=h[4]:raise ValueError("reference nesting")
            zz=Counter(pairs=1,valid=int(valid),mask_correct=int(valid and em==om),both_bounds=int(bd),joint_endpoints=int(joint),bound_delta_correct=int(delta),endpoint_delta_correct=int(joint and delta),
                 spillover_bounds=int(g[3:]==h[3:] and valid and y[3:]!=v[3:]),missed_bound_change=int(g[3:]!=h[3:] and valid and y[3:]==v[3:]))
            for t in (tag,tag+(":bounds_invariant" if g[3:]==h[3:] else ":bounds_changed")):pairs[t].update(zz)
    return dict(counts=dict(counts),pairs=dict(pairs))
def read(path):
    out={}
    for l in Path(path).read_text().splitlines():
        r=json.loads(l)
        if set(r)!={"id","answer"} or not isinstance(r["id"],str) or not isinstance(r["answer"],str) or r["id"] in out:raise ValueError("prediction schema")
        out[r["id"]]=r["answer"]
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,required=True);a=p.parse_args();print(json.dumps(evaluate(read_split(a.split),read(a.predictions)),sort_keys=True,indent=2))
