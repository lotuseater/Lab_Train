"""Scripted controls only; none are trained model predictions."""
from fractions import Fraction as F
import json
from audit import load,parse,render,wheel,score
CASES=("gold","incorrect_batch_gold_posterior","incorrect_batch_recomputed","right_counts_complement","count_plus_one_gold_posterior","iid","constant_half","copy_as_original_gold_posterior","unreduced","unparseable","partial_invalid")
def predict(row,kind):
    n,k,p=parse(row["answer"])
    if kind in ("incorrect_batch_gold_posterior","incorrect_batch_recomputed"):
        k=n-1 if k==n else n
        if kind=="incorrect_batch_recomputed":p=wheel(row,shared=(k==n-1))[0]
    elif kind=="right_counts_complement":p=1-p
    elif kind=="count_plus_one_gold_posterior":n+=1;k+=1
    elif kind=="iid":k=n;p=wheel(row,shared=False)[0]
    elif kind=="constant_half":p=F(1,2)
    elif kind=="copy_as_original_gold_posterior" and row["copy"]>=0:n+=1;k+=1
    elif kind=="unreduced":return f"{n} {k} {2*p.numerator}/{2*p.denominator}"
    elif kind=="unparseable":return "?"
    elif kind=="partial_invalid" and row["a"]!=row["b"]:return f"{n} {k} 2/2"
    return render(n,k,p)
def run():
    rs=load()
    return {"kind":"dev-only synthetic symbolic controls","source_rows":len(rs),"controls":{kind:score(rs,{r["id"]:predict(r,kind) for r in rs}) for kind in CASES}}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
