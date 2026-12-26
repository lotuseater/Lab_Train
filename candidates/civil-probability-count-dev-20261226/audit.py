"""Add-only dev audit; never reads train or test. Counts, rational posterior, and toy masses."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
from itertools import product
import gzip, hashlib, json, re, sys, argparse
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent.parent
SRC=ROOT.parent/"civil-lab-measurement-dependence-20261226"
AXES=("group_id","language","a","b","c","shared","swap","copy")
THRESHOLD=F(9,10)
def verify_sources():
    lines=(ROOT/"SOURCES.tsv").read_text().splitlines()
    expected={"build.py","inverse_check.py","score.py","stories.psv","forms.psv","dev.en.jsonl.gz","dev.uk.jsonl.gz"}
    if lines[0]!="path\tblob_sha":raise ValueError("pin header")
    seen=set()
    for line in lines[1:]:
        rel,h=line.split("\t");p=REPO/rel
        if p.parent!=SRC or p.name not in expected or p.name in seen:raise ValueError("unexpected pin")
        seen.add(p.name);b=p.read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("pin mismatch: "+rel)
    if seen!=expected:raise ValueError("missing pins")
def parse(answer):
    # Same grammar as frozen original, independently implemented. Invalid rational not valid probability.
    if not isinstance(answer,str):return None,None,None
    m=re.fullmatch(r"\s*([0-9]{1,2})\s+([0-9]{1,2})\s+([0-9]{1,8})/([1-9][0-9]{0,7})\s*",answer)
    if not m:return None,None,None
    n,k,a,b=map(int,m.groups());q=F(a,b)
    return n,k,q if a<=b and q.numerator==a and q.denominator==b else None
def render(n,k,q):return f"{n} {k} {q.numerator}/{q.denominator}"
def wheel(row,shared=None,swap=None):
    # Independently count equally likely outcomes including truth, two mode bits and sectors.
    a,b,c,sh,sw=(row[x] for x in ("a","b","c","shared","swap"))
    sh=sh if shared is None else shared;sw=sw if swap is None else swap
    r,s=(F(3,4),F(2,3)) if not sw else (F(2,3),F(3,4))
    hit=[0,0];all_n=0
    for h,mode,x,y,z in product(range(2),range(2),range(r.denominator),range(r.denominator),range(s.denominator)):
        A=h if x<r.numerator else 1-h
        B=A if sh and mode==0 else (h if y<r.numerator else 1-h)
        C=h if z<s.numerator else 1-h
        all_n+=1
        if A==a and B==b and (c is None or C==c):hit[h]+=1
    return F(hit[1],sum(hit)),F(sum(hit),all_n)
def load():
    verify_sources()
    # Only after verifying all seven source pins, use its finite rendered-text inverse.
    sys.path.insert(0,str(SRC))
    from inverse_check import inverse
    rs=[]
    for lang in ("en","uk"):
        with gzip.open(SRC/f"dev.{lang}.jsonl.gz","rt",encoding="utf-8") as f:
            for line in f:
                r=json.loads(line);z=inverse(r["prompt"])
                if any(r[k]!=v for k,v in z.items()) or r["split"]!="dev" or r["language"]!=lang:raise ValueError("text inversion")
                i=tuple(r[x] for x in AXES)
                if r["id"]!="clmd-"+hashlib.sha256(json.dumps(i,separators=(",",":")).encode()).hexdigest():raise ValueError("id mismatch")
                p,w=wheel(r);n=2+int(r["c"] is not None);k=n-int(r["shared"])
                if (n,k,p)!=parse(r["answer"]) or w!=F(r["weight"]):raise ValueError("wheel mismatch")
                rs.append(r)
    if len(rs)!=864 or len({r["id"] for r in rs})!=864 or len({tuple(r[x] for x in AXES) for r in rs})!=864:raise ValueError("dev size")
    cells=defaultdict(F)
    for r in rs:
        cell=tuple(r[k] for k in ("group_id","language","shared","swap","copy"))+(r["c"] is None,)
        cells[cell]+=F(r["weight"])
    if len(cells)!=144 or set(cells.values())!={F(1)}:raise ValueError("design normalization")
    return rs
def read_predictions(path):
    out={}
    for line in Path(path).read_text().splitlines():
        r=json.loads(line)
        if set(r)!={"id","answer"} or not isinstance(r["id"],str) or not isinstance(r["answer"],str) or r["id"] in out:raise ValueError("bad prediction")
        out[r["id"]]=r["answer"]
    return out
def exact(x):return f"{x.numerator}/{x.denominator}"
def fraction_or_null(a,b):return exact(a/b) if b else None
def mass_view(rows):
    # Every row is (weight, reference posterior, supplied posterior, counts correct).
    W=N=V=VN=C=FC=CC=FCC=WC=FWC=F(0)
    for w,p,q,ok in rows:
        W+=w;N+=w*(1-p)
        if q is not None:
            V+=w;VN+=w*(1-p)
            if q>=THRESHOLD:
                C+=w;FC+=w*(1-p)
                if ok:CC+=w;FCC+=w*(1-p)
                else:WC+=w;FWC+=w*(1-p)
    return {"mass":{k:exact(v) for k,v in zip(("design","not_H","valid_probability","valid_not_H","confirm","false_confirm","confirm_correct_counts","false_confirm_correct_counts","confirm_wrong_counts","false_confirm_wrong_counts"),(W,N,V,VN,C,FC,CC,FCC,WC,FWC))},
      "coverage":fraction_or_null(V,W),"confirmation_coverage":fraction_or_null(C,W),"FCR":fraction_or_null(FC,N),"FDR":fraction_or_null(FC,C),
      "valid_given_not_H":fraction_or_null(VN,N),"FDR_correct_counts_among_confirmations":fraction_or_null(FCC,CC),"FDR_wrong_counts_among_confirmations":fraction_or_null(FWC,WC)}
def score(rs,pred):
    if set(pred)!={r["id"] for r in rs}:raise ValueError("incomplete or foreign predictions")
    metrics=defaultdict(Counter);masses=defaultdict(list);by_axis={tuple(r[k] for k in AXES):r for r in rs};values={}
    for r in rs:
        g=parse(r["answer"]);y=parse(pred[r["id"]]);n,k,q=y;ng,kg,p=g
        nc=n==ng;kc=k==kg;pc=q==p;cc=nc and kc
        # Only when the original count is correct and a legal batch count supplied:
        # under fixed observed signs and reliabilities, count k determines one of the two toy mechanisms.
        eligible=nc and k in (ng,ng-1) and q is not None
        implied=wheel(r,shared=(k==ng-1))[0] if eligible else None
        consistency=eligible and q==implied
        fields={"rows":1,"valid_triple":int(None not in y),"probability_valid":int(q is not None),
           "readings_correct":int(nc),"batches_correct":int(kc),"counts_correct":int(cc),"posterior_correct":int(pc),"joint_correct":int(cc and pc),
           "counts_correct_posterior_wrong":int(cc and not pc),"counts_wrong_posterior_correct":int(not cc and pc),"both_wrong":int(not cc and not pc),
           "counts_unparsed":int(n is None or k is None),
           "counts_outside_toy_domain":int(n is not None and k is not None and (n not in (2,3) or k not in (n,n-1))),
           "conditional_batch_consistency_eligible":int(eligible),"conditional_batch_consistent":int(consistency),
           "wrong_batch_consistency_eligible":int(eligible and not kc),"wrong_batch_consistent":int(consistency and not kc)}
        for tag in ("all","language="+r["language"],"group="+r["group_id"],"shared="+str(r["shared"]),"missing="+str(r["c"] is None),"opposed="+str(r["a"]!=r["b"])):
            metrics[tag].update(fields);masses[tag].append((F(r["weight"]),p,q,cc))
        values[r["id"]]=(g,y)
    pairs=defaultdict(Counter)
    def edge(r,s,tag):
        g,y=values[r["id"]];h,z=values[s["id"]]
        for name,indices in (("readings",(0,)),("batches",(1,)),("posterior",(2,)),("joint",(0,1,2))):
            a=tuple(g[i] for i in indices);b=tuple(h[i] for i in indices);u=tuple(y[i] for i in indices);v=tuple(z[i] for i in indices)
            valid=None not in u+v;delta=tuple(j-i for i,j in zip(a,b));mask=tuple(x!=0 for x in delta)
            got=tuple(j-i for i,j in zip(u,v)) if valid else None
            endpoints=u==a and v==b
            for view in ("all","changed" if any(mask) else "invariant"):
                c=pairs[f"{tag}:{name}:{view}"]
                c.update({"pairs":1,"valid":int(valid),"mask_correct":int(valid and tuple(x!=0 for x in got)==mask),"delta_correct":int(valid and got==delta),"endpoints_correct":int(endpoints),"endpoint_delta_correct":int(endpoints and got==delta)})
    for r in rs:
        k=tuple(r[x] for x in AXES)
        for axis,u,v in (("language","en","uk"),("shared",False,True),("swap",0,1),("copy",-1,0),("copy",-1,1),("c",None,0),("c",None,1),("c",0,1)):
            if r[axis]==u:
                q=list(k);q[AXES.index(axis)]=v;edge(r,by_axis[tuple(q)],axis+":"+str(u)+"->"+str(v))
    return {"counts":dict(metrics),"pairs":dict(pairs),"toy_exact_masses":{k:mass_view(v) for k,v in masses.items()}}
def main():
    p=argparse.ArgumentParser();p.add_argument("predictions");a=p.parse_args();print(json.dumps(score(load(),read_predictions(a.predictions)),sort_keys=True,indent=2))
if __name__=="__main__":main()
