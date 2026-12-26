"""Independent truth, semantic validity, coherence, and rename equivariance."""
import argparse,json
from collections import defaultdict
from build import cases,names,rows,TASKS
from graph import edges,status
CASE={s["id"]:s for s in cases()}
def normalized(r,v):
    c=set(CASE[r["group"]]["codes"]);n=len(c);t=r["task"]
    def pair(x):
        if not isinstance(x,list) or len(x)!=2 or any(not isinstance(y,str) or y not in c for y in x) or x[0]==x[1]:raise ValueError("invalid pair")
        return tuple(x)
    if t=="anchor":return pair(v)
    if t=="certain":
        if not isinstance(v,list):raise ValueError("list")
        p=list(map(pair,v))
        if len(set(p))!=len(p):raise ValueError("duplicate pairs")
        return tuple(sorted(p))
    if t=="alternatives":
        if not isinstance(v,list):raise ValueError("list")
        ps=[]
        for p in v:
            if not isinstance(p,list) or len(p)!=n or any(not isinstance(x,str) or x not in c for x in p) or len(set(p))!=n:raise ValueError("invalid path")
            ps.append(tuple(p))
        if len(ps)!=len(set(ps)):raise ValueError("duplicate paths")
        return tuple(sorted(ps))
    if t.startswith("query"):
        if not isinstance(v,str) or v not in ("certain","excluded","possible"):raise ValueError("query status")
        return v
    raise ValueError(t)
def rename_value(r,v):
    s=CASE[r["group"]];m=dict(zip(names(s,0),names(s,1)))
    if r["task"].startswith("query"):return v
    if r["task"]=="anchor":return tuple(m[x] for x in v)
    return tuple(sorted(tuple(m[x] for x in p) for p in v))
def score(rs,pred):
    byid={r["id"]:r for r in rs}
    if set(pred)-set(byid):raise ValueError("unknown id")
    valid={};good={}
    for k,r in byid.items():
        if k in pred:
            try:valid[k]=normalized(r,pred[k])
            except (ValueError,TypeError):pass
        good[k]=k in valid and valid[k]==normalized(r,r["gold"])
    def rates(g):return {"correct":sum(good[r["id"]] for r in g),"valid":sum(r["id"] in valid for r in g),"total":len(g)}
    def groups(*fs):
        out=defaultdict(list)
        for r in rs:out[tuple(str(r[f]) for f in fs)].append(r)
        return out
    def strata(f):return {k[0]:rates(v) for k,v in sorted(groups(f).items())}
    def allright(gs):return [sum(all(good[r["id"]] for r in g) for g in gs.values()),len(gs)]
    coherence=grounded=valid_set=0
    sub=groups("world","renamed","language")
    for g in sub.values():
        m={r["task"]:r for r in g}
        if set(m)!=set(TASKS):raise ValueError("incomplete task group")
        p={t:valid.get(r["id"]) for t,r in m.items()}
        ps=p["alternatives"];actual=normalized(m["alternatives"],m["alternatives"]["gold"])
        okset=bool(ps) and set(ps)<=set(actual)
        valid_set+=okset
        if not ps or any(p[t] is None for t in TASKS):continue
        a=p["anchor"];e=set(edges(ps[0]))
        for x in ps[1:]:e.intersection_update(edges(x))
        s=CASE[g[0]["group"]];nm=names(s,g[0]["renamed"]);q=tuple(nm[i] for i in s["query"])
        ok=(a in e and tuple(sorted(e))==p["certain"] and
            p["query_forward"]==status(ps,q) and p["query_reverse"]==status(ps,q[::-1]))
        coherence+=ok
        grounded+=ok and okset and good[m["anchor"]["id"]]
    def contrasts(gs):
        d=defaultdict(lambda:[0,0])
        for g in gs.values():
            if len(g)!=2:raise ValueError("incomplete contrast")
            a,b=g;changed=normalized(a,a["gold"])!=normalized(b,b["gold"])
            k="changed" if changed else "unchanged"
            d[k][0]+=all(good[r["id"]] for r in g);d[k][1]+=1
            if a["task"]==b["task"]:
                d[a["task"]+"_"+k][0]+=all(good[r["id"]] for r in g);d[a["task"]+"_"+k][1]+=1
        return dict(d)
    ren=groups("world","language","task");equiv=0
    for g in ren.values():
        if len(g)!=2:raise ValueError("incomplete rename")
        a,b=sorted(g,key=lambda r:r["renamed"])
        equiv+=a["id"] in valid and b["id"] in valid and rename_value(a,valid[a["id"]])==valid[b["id"]]
    qgroups=defaultdict(list)
    for r in rs:
        if r["task"].startswith("query"):qgroups[(r["world"],r["renamed"],r["language"])].append(r)
    bilingual=groups("world","renamed","task")
    return dict(overall=rates(rs),task=strata("task"),language=strata("language"),domain=strata("domain"),size=strata("size"),group=strata("group"),
                all5=allright(sub),all20=allright(groups("world")),all40=allright(groups("group")),
                structural_valid_feasible_set=[valid_set,len(sub)],internal_coherence=[coherence,len(sub)],grounded_coherence=[grounded,len(sub)],
                rename_equivariance=[equiv,len(ren)],rename_both_correct=allright(ren),bilingual_both_correct=allright(bilingual),
                query_reverse=contrasts(qgroups),graph_twins=contrasts(groups("group","renamed","language","task")))
def read_predictions(path):
    def strict(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    p={}
    with open(path,encoding="utf-8") as f:
        for line in f:
            if not line.strip():continue
            r=json.loads(line,object_pairs_hook=strict,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
            if not isinstance(r,dict) or set(r)!={"id","answer"} or not isinstance(r["id"],str) or r["id"] in p:raise ValueError("prediction schema")
            p[r["id"]]=r["answer"]
    return p
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--split",choices=("dev","test"),required=True);a.add_argument("predictions");args=a.parse_args()
    print(json.dumps(score([r for r in rows() if r["split"]==args.split],read_predictions(args.predictions)),indent=2,sort_keys=True))
