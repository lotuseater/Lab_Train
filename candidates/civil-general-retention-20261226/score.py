"""Exact short-answer controls and paired, group-weighted retention comparison."""
from collections import defaultdict
from pathlib import Path
import argparse,gzip,json,random,statistics
from build import ROOT,SPLITS,LANGS,SKILLS,WORLDS,norm
from strata import annotations,strata
def predictions(path):
    result={}
    for line in Path(path).read_text().splitlines():
        p=json.loads(line);i=p["id"];a=p["answer"]
        if not isinstance(i,str) or not isinstance(a,str) or i in result:raise ValueError("malformed/duplicate prediction")
        result[i]=a
    return result
def exact(rows,pred,complete=True):
    ids={r["id"] for r in rows}
    if len(rows)!=len(ids) or set(pred)-ids:raise ValueError("unexpected ID")
    if complete and ids!=set(pred):raise ValueError("missing predictions; no paired comparison on incomplete output")
    if any(not isinstance(a,str) for a in pred.values()):raise ValueError("answer must be string")
    return {r["id"]:r["id"] in pred and norm(pred[r["id"]]) in {norm(a) for a in r["accepted"]} for r in rows}
def summarize(rows,ok):
    groups=defaultdict(list);skills=defaultdict(list);langs=defaultdict(list);worlds=defaultdict(list)
    wpair=defaultdict(dict);bpair=defaultdict(list);qpair=defaultdict(list)
    ann=annotations(); strata_groups=defaultdict(lambda:defaultdict(list)); strata_rows=defaultdict(lambda:defaultdict(list))
    for r in rows:
        a=ok[r["id"]]
        for axis,key in strata(r,ann).items():
            strata_rows[axis][key].append(a);strata_groups[axis][key].append(r["group_id"])
        groups[r["group_id"]].append(a);skills[r["skill"]].append(a);langs[r["language"]].append(a);worlds[r["world"]].append(a)
        wpair[r["group_id"],r["language"],r["question"]][r["world"]]=a
        bpair[r["group_id"],r["world"],r["question"]].append(a)
        qpair[r["group_id"],r["world"],r["language"]].append(a)
    if any(set(m)!=set(WORLDS) for m in wpair.values()) or any(len(m)!=2 for m in (*bpair.values(),*qpair.values())):raise ValueError("incomplete control pairs")
    def cnt(m):return {"correct":sum(m),"total":len(m)}
    def breakdown(m):return {k:cnt(v) for k,v in sorted(m.items())}
    pairs={w:cnt([m["base"] and m[w] for m in wpair.values()]) for w in ("changed","irrelevant")}
    pair_strata=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for (g,l,q),m in wpair.items():
        for axis in ("operation","answer_mode"):
            for w in ("changed","irrelevant"):
                pair_strata[axis][ann[g][axis]][w].append(m["base"] and m[w])
    pair_strata={axis:{k:{w:cnt(vals) for w,vals in sorted(p.items())} for k,p in sorted(m.items())} for axis,m in sorted(pair_strata.items())}
    pairs["bilingual"]=cnt([all(m) for m in bpair.values()])
    pairs["wording"]=cnt([all(m) for m in qpair.values()])
    stratified={axis:{k:dict(cnt(vals),groups=len(set(strata_groups[axis][k]))) for k,vals in sorted(m.items())} for axis,m in sorted(strata_rows.items())}
    return dict(stratified=stratified,stratified_world_pairs=pair_strata,overall=cnt(list(ok.values())),group_macro=statistics.mean(sum(m)/len(m) for m in groups.values()),
        by_group=breakdown(groups),by_skill=breakdown(skills),by_language=breakdown(langs),by_world=breakdown(worlds),pairs=pairs)
def compare(rows,before,after,bootstrap=5000):
    b=exact(rows,before);a=exact(rows,after)
    g=defaultdict(list)
    for r in rows:
        i=r["id"];g[r["group_id"]].append(int(a[i])-int(b[i]))
    deltas=[statistics.mean(m) for m in g.values()]
    ann=annotations();sg=defaultdict(lambda:defaultdict(list))
    for key,m in g.items():
        for axis in ("operation","answer_mode"):sg[axis][ann[key][axis]].append(statistics.mean(m))
    stratified_group_delta={axis:{k:dict(groups=len(vals),macro_delta=statistics.mean(vals)) for k,vals in sorted(m.items())} for axis,m in sorted(sg.items())}
    rng=random.Random(20261226)
    if bootstrap<100:raise ValueError("need at least 100 resamples")
    samples=sorted(statistics.mean(rng.choices(deltas,k=len(deltas))) for _ in range(bootstrap))
    return dict(before=summarize(rows,b),after=summarize(rows,a),
        improved=sum(a[i] and not b[i] for i in b),regressed=sum(b[i] and not a[i] for i in b),
        unchanged=sum(b[i]==a[i] for i in b),group_deltas={k:statistics.mean(v) for k,v in sorted(g.items())},
        stratified_group_delta=stratified_group_delta,group_macro_delta=statistics.mean(deltas),group_bootstrap_95=[samples[int(.025*(bootstrap-1))],samples[int(.975*(bootstrap-1))]],
        group_count=len(g),bootstrap_samples=bootstrap)
def load_split(split):
    with gzip.open(ROOT/f"{split}.jsonl.gz","rt") as f:return [json.loads(l) for l in f]
def main():
    p=argparse.ArgumentParser();p.add_argument("--split",choices=SPLITS,default="test");p.add_argument("--before",required=True);p.add_argument("--after")
    a=p.parse_args();rows=load_split(a.split);b=predictions(a.before)
    print(json.dumps(compare(rows,b,predictions(a.after)) if a.after else summarize(rows,exact(rows,b)),indent=2,sort_keys=True))
if __name__=="__main__":main()
