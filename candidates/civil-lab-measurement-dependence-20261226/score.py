"""Exact finite task scorer, plus model-implied probability diagnostics (not field calibration)."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import argparse,gzip,json,math,re
from build import ROOT,SPLITS,LANGS,rows
AXES=("group_id","language","a","b","c","shared","swap","copy")
FIELDS=("readings","batches","posterior","joint")
def ident(r):return tuple(r[k] for k in AXES)
def parse(v):
    if not isinstance(v,str):return (None,)*3
    m=re.fullmatch(r"\s*([0-9]{1,2})\s+([0-9]{1,2})\s+([0-9]{1,8})/([1-9][0-9]{0,7})\s*",v)
    if not m:return (None,)*3
    a,b,n,d=map(int,m.groups());q=Q(n,d)
    return a,b,q if n<=d and q.denominator==d and q.numerator==n else None
def read_pred(p):
    out={}
    for l in Path(p).read_text().splitlines():
        r=json.loads(l)
        if set(r)!={"id","answer"} or r["id"] in out or not isinstance(r["answer"],str):raise ValueError("bad or duplicate prediction")
        out[r["id"]]=r["answer"]
    return out
def ratio(n,d):return float(n/d) if d else None
def evaluate(rs,pred):
    if set(pred)!={r["id"] for r in rs}:raise ValueError("incomplete or foreign predictions")
    idx={ident(r):r for r in rs}
    if len(idx)!=len(rs):raise ValueError("duplicate axis identity")
    counts=defaultdict(lambda:[0,0]);per=defaultdict(lambda:[0,0]);pairs=defaultdict(lambda:[0,0])
    prob_weight=total_weight=Q();true_negative_weight=Q();neg_valid=Q();confirmed=Q();false_confirm=Q()
    brier=0.;nll=0.;inf_weight=Q();values={};flags={}
    def add(d,k,v):d[k][0]+=int(v);d[k][1]+=1
    for r in rs:
        y=parse(pred[r["id"]]);g=parse(r["answer"]);f=tuple(x==z for x,z in zip(y,g));f=(*f,all(f))
        values[r["id"]]=y;flags[r["id"]]=f
        for field,v in zip(FIELDS,f):
            for tag in ("all",r["language"],"shared="+str(r["shared"]),"copy="+str(r["copy"]),"missing="+str(r["c"] is None),"opposed="+str(r["a"]!=r["b"]),"swap="+str(r["swap"])):
                add(counts,tag+":"+field,v)
            add(per,r["group_id"]+":"+field,v)
        for tag in ("all",r["language"],"shared="+str(r["shared"]),"copy="+str(r["copy"]),"missing="+str(r["c"] is None),"opposed="+str(r["a"]!=r["b"]),"swap="+str(r["swap"])):
            add(counts,tag+":probability_coverage",y[-1] is not None)
        add(per,r["group_id"]+":probability_coverage",y[-1] is not None)
        w=Q(r["weight"]);p=g[-1];total_weight+=w;true_negative_weight+=w*(1-p)
        q=y[-1]
        if q is not None:
            prob_weight+=w;neg_valid+=w*(1-p)
            brier+=float(w*(p*(1-q)**2+(1-p)*q*q))
            if q in (0,1):inf_weight+=w
            else:nll-=float(w)*(float(p)*math.log(float(q))+float(1-p)*math.log1p(-float(q)))
            if q>=Q(9,10):confirmed+=w;false_confirm+=w*(1-p)
    # Each edge is counted once; all dimensions expected to be fully crossed.
    def edge(r,s,tag):
        ys,zs=values[r["id"]],values[s["id"]]
        g,h=parse(r["answer"]),parse(s["answer"])
        for i,f in enumerate(FIELDS):
            changed=(g!=h) if i==3 else g[i]!=h[i]
            add(pairs,f"{tag}:{f}:"+("changed" if changed else "invariant"),flags[r["id"]][i] and flags[s["id"]][i])
        if tag=="language":add(pairs,"language:known_posterior_agreement",ys[-1] is not None and zs[-1] is not None and ys[-1]==zs[-1])
    for r in rs:
        k=ident(r)
        def mate(axis,v):
            z=list(k);z[AXES.index(axis)]=v;return idx[tuple(z)]
        for axis,u,v in (("language","en","uk"),("shared",False,True),("swap",0,1),("copy",-1,0),("copy",-1,1),("copy",0,1),("c",None,0),("c",None,1),("c",0,1)):
            if r[axis]==u:edge(r,mate(axis,v),f"{axis}:{u}->{v}" if axis!="language" else "language")
        if r["a"]==0 and r["b"]==1:
            k2=list(k);k2[2],k2[3]=1,0;edge(r,idx[tuple(k2)],"initial_swap")
        if r["a"]==0:
            k2=list(k);k2[2],k2[3]=1,1-r["b"];k2[4]=None if r["c"] is None else 1-r["c"]
            edge(r,idx[tuple(k2)],"sign_complement")
    groups=sorted({r["group_id"] for r in rs})
    macro={x:sum(per[g+":"+x][0]/per[g+":"+x][1] for g in groups)/len(groups) for x in FIELDS}
    return dict(rows=len(rs),counts=dict(counts),group_counts=dict(per),group_macro=macro,pairs=dict(pairs),
                model_implied=dict(valid_probability_mass=ratio(prob_weight,total_weight),expected_brier_valid=brier/float(prob_weight) if prob_weight else None,
                expected_nll_valid=nll/float(prob_weight) if prob_weight and not inf_weight else None,
                infinite_nll_mass=ratio(inf_weight,total_weight),confirmation_coverage=ratio(confirmed,total_weight),
                false_confirmation_conditional_truth_false=ratio(false_confirm,true_negative_weight),
                valid_mass_given_truth_false=ratio(neg_valid,true_negative_weight),false_among_confirmations=ratio(false_confirm,confirmed)),
                note="Expected metrics under stipulated toy law, conditional on fixed design axes; not calibrated real-world confidence. Invalid probability mass explicit; probability-only Brier/NLL on valid responses, NLL null when infinite or absent. Variants correlated.")
def read_split(s):
    return [json.loads(x) for l in LANGS for x in gzip.open(ROOT/f"{s}.{l}.jsonl.gz","rt")]
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,required=True);a=p.parse_args()
    print(json.dumps(evaluate(read_split(a.split),read_pred(a.predictions)),indent=2,sort_keys=True))
