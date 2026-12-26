"""Subprocess entrypoint: derive target-redacted views of original #210 train/dev only."""
import sys,gzip,json
from pathlib import Path
SRC=Path(__file__).resolve().parent.parent/"civil-arithmetic-edge-cases-20261226"
sys.path.insert(0,str(SRC))
from inverse_check import inverse
from build import load,KIND
ST,FORMS=load()
def run():
    for split in ("train","dev"):
        for lang in ("en","uk"):
            with gzip.open(SRC/f"{split}.{lang}.jsonl.gz","rt") as f:
                for line in f:
                    r=json.loads(line);z=inverse(r["prompt"])
                    if any(tuple(r[k])!=v if isinstance(v,tuple) and k!="values" else tuple(map(tuple,r[k]))!=v if k=="values" else r[k]!=v for k,v in z.items()):raise ValueError("prior inverse mismatch")
                    t=z["target"];ctx,rule,a,b,query=r["prompt"].splitlines();st=ST[r["group_id"],lang]
                    target_line=a if "«"+st["names"][t]+"»" in a else b
                    if "«"+st["names"][t]+"»" not in target_line:raise ValueError("target line")
                    redacted="\n".join([ctx,rule,*["[TARGET CARD REDACTED]" if x==target_line else x for x in (a,b)],query])
                    # Cases determined from visible finite-grammar values, not given to redacted lexical baseline.
                    def kind(p,q):
                        if p is None:return 11 if q is None else 9
                        if q is None:return 10
                        if p==q:return 0 if p>0 else 1 if p<0 else 2
                        if p==0:return 3
                        if q==0:return 4
                        if p==-q:return 5 if p>0 else 6
                        return 7 if p>0 else 8
                    kinds=[kind(*v) for v in z["values"]]
                    if any(KIND[k]!=r["case_a" if i==0 else "case_b"] for i,k in enumerate(kinds)):raise ValueError("case mismatch")
                    p=z["answer"].split()[-1]
                    print(json.dumps(dict(id=r["id"],split=split,language=lang,target=t,orientation=z["orientation"],op=z["op"],target_case=kinds[t],foil_case=kinds[1-t],scalar="undefined" if p=="?" else "zero" if p=="0" else "nonzero",redacted=redacted),ensure_ascii=False))
if __name__=="__main__":run()
