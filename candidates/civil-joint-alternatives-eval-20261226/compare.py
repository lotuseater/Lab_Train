"""Paired before/after diagnostic, no automatic noninferiority declaration."""
from collections import defaultdict
import argparse, hashlib, json
from build import ROOT, rows
from score import normalized, read_predictions, score

def compare(rs,before,after):
    ids={r["id"] for r in rs}
    if set(before)!=ids or set(after)!=ids:raise ValueError("paired arms require complete exact IDs")
    def correctness(pred):
        flags={}
        for r in rs:
            try:flags[r["id"]]=normalized(r,pred[r["id"]])==normalized(r,r["gold"])
            except (ValueError,TypeError):flags[r["id"]]=False
        return flags
    a,b=correctness(before),correctness(after)
    def delta(groups):
        def one(g):
            ai=sum(a[x] for x in g);bi=sum(b[x] for x in g)
            return dict(total=len(g),before=ai,after=bi,improved=sum(b[x] and not a[x] for x in g),
                        regressed=sum(a[x] and not b[x] for x in g),delta=(bi-ai)/len(g))
        return {k:one(g) for k,g in groups.items()}
    def group_by(key):
        g=defaultdict(list)
        for r in rs:g[r[key]].append(r["id"])
        return g
    scopes={"overall":delta({"all":list(ids)})["all"]}
    for field in ("group","task","domain","language"):scopes[field]=delta(group_by(field))
    g=scopes["group"]
    scopes["group_macro_delta"]=sum(v["delta"] for v in g.values())/len(g)
    w=group_by("world")
    aw={k:all(a[x] for x in v) for k,v in w.items()}
    bw={k:all(b[x] for x in v) for k,v in w.items()}
    scopes["complete_worlds"]={"total":len(w),"before":sum(aw.values()),"after":sum(bw.values()),
        "improved":sum(bw[k] and not aw[k] for k in w),"regressed":sum(aw[k] and not bw[k] for k in w)}
    sa,sb=score(rs,before),score(rs,after)
    scopes["coherence_three"]={"before":sa["coherence_three"],"after":sb["coherence_three"]}
    return scopes
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--split",choices=("dev","test"),required=True)
    a.add_argument("--before",required=True);a.add_argument("--after",required=True)
    args=a.parse_args()
    rs=[r for r in rows() if r["split"]==args.split]
    p=ROOT/f"{args.split}.jsonl.gz"
    result=compare(rs,read_predictions(args.before),read_predictions(args.after))
    result["dataset_sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
    result["interpretation"]="Descriptive paired group-level effects only; no independent-row or noninferiority claim."
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":main()
