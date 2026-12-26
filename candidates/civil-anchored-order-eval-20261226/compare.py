"""Paired descriptive evaluation on an exact ID set; not a promotion rule."""
import argparse,hashlib,json
from collections import defaultdict
from build import ROOT,rows
from score import normalized,read_predictions,score
def compare(rs,before,after):
    ids={r["id"] for r in rs}
    if set(before)!=ids or set(after)!=ids:raise ValueError("paired arms must cover exact IDs")
    def flags(pred):
        out={}
        for r in rs:
            try:out[r["id"]]=normalized(r,pred[r["id"]])==normalized(r,r["gold"])
            except (ValueError,TypeError):out[r["id"]]=False
        return out
    a,b=flags(before),flags(after)
    def delta(keys):
        n=len(keys);x=sum(a[k] for k in keys);y=sum(b[k] for k in keys)
        return dict(total=n,before=x,after=y,improved=sum(b[k] and not a[k] for k in keys),
                    regressed=sum(a[k] and not b[k] for k in keys),delta=(y-x)/n)
    def group(field):
        out=defaultdict(list)
        for r in rs:out[str(r[field])].append(r["id"])
        return out
    d={"overall":delta(ids)}
    for field in ("group","task","language","size","domain"):
        d[field]={k:delta(v) for k,v in group(field).items()}
    d["group_macro_delta"]=sum(x["delta"] for x in d["group"].values())/len(d["group"])
    w=group("world");aw={k:all(a[i] for i in w[k]) for k in w};bw={k:all(b[i] for i in w[k]) for k in w}
    d["complete_worlds"]=dict(total=len(w),before=sum(aw.values()),after=sum(bw.values()),improved=sum(bw[k] and not aw[k] for k in w),regressed=sum(aw[k] and not bw[k] for k in w))
    x,y=score(rs,before),score(rs,after)
    for k in ("internal_coherence","grounded_coherence","rename_equivariance","structural_valid_feasible_set"):
        d[k]={"before":x[k],"after":y[k]}
    return d
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--split",choices=("dev","test"),required=True);p.add_argument("--before",required=True);p.add_argument("--after",required=True);a=p.parse_args()
    rs=[r for r in rows() if r["split"]==a.split]
    d=compare(rs,read_predictions(a.before),read_predictions(a.after));d["dataset_sha256"]=hashlib.sha256((ROOT/f"{a.split}.jsonl.gz").read_bytes()).hexdigest()
    print(json.dumps(d,sort_keys=True,indent=2))
