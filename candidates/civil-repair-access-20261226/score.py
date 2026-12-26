"""Strict triple classification, separate evidence, repair duty and slot access."""
from collections import defaultdict
from pathlib import Path
import argparse,json
from build import rows,LABELS
FIELDS=("group_id","language","a","b","role","booking","attr","target","copy")
TASKS=("evidence","duty","access")
AXES=("role","booking","attr","target","copy","a","b")
def key(r):return tuple(r[k] for k in FIELDS)
def canonical(l,s):
    if not isinstance(s,str):raise ValueError("nontext prediction")
    p=s.strip().casefold().split()
    if len(p)!=3:return (None,None,None)
    mp=[{LABELS[l][k]:k for k in ("support","refute","open","conflict")},{LABELS[l][True]:True,LABELS[l][False]:False}]
    return tuple(mp[min(i,1)].get(x) for i,x in enumerate(p))
def score(rs,pred):
    if len({r["id"] for r in rs})!=len(rs) or set(pred)!={r["id"] for r in rs}:raise ValueError("complete exact IDs required")
    idx={key(r):r for r in rs}
    if len(idx)!=len(rs):raise ValueError("duplicate pair key")
    gold={r["id"]:(r["label"],r["duty"],r["access"]) for r in rs}
    got={r["id"]:canonical(r["language"],pred[r["id"]]) for r in rs}
    right={i:tuple(a==b for a,b in zip(v,gold[i])) for i,v in got.items()}
    stats=defaultdict(lambda:[0,0]);groups=defaultdict(lambda:[0,0])
    def add(k,ok):stats[k][0]+=bool(ok);stats[k][1]+=1
    for r in rs:
        i=r["id"];v=right[i];g=gold[i];p=got[i];k=key(r)
        add("joint",all(v));groups[r["group_id"]][0]+=all(v);groups[r["group_id"]][1]+=1
        add("joint:"+r["language"],all(v))
        for j,t in enumerate(TASKS):
            add(t,v[j]);add(t+":"+r["language"],v[j]);add(t+":invalid",p[j] is None)
            add(t+":gold:"+str(g[j]),v[j])
        if g[0] in ("support","refute"):
            add("settled_direction",v[0]);add("settled_false_open",p[0]=="open")
        if g[0]!="open":add("nonopen_false_open",p[0]=="open")
        if g[0]=="open":add("open_recall",v[0])
        if g[0]=="conflict":add("conflict_recall",v[0])
        if r["language"]=="en":
            kk=list(k);kk[1]="uk";t=idx[tuple(kk)];zz=right[t["id"]];pp=got[t["id"]]
            for j,n in enumerate(TASKS):
                add(n+":bilingual_both_correct",v[j] and zz[j]);add(n+":bilingual_known_agreement",p[j] is not None and p[j]==pp[j])
            add("joint:bilingual_both_correct",all(v) and all(zz))
        for axis in AXES:
            j=FIELDS.index(axis)
            # Every unordered edge on sign axis, 0<1<2; others binary.
            choices=range(r[axis]+1,3) if axis in ("a","b") else ((1,) if not r[axis] else ())
            for z in choices:
                kk=list(k);kk[j]=z;t=idx[tuple(kk)];other=gold[t["id"]];w=right[t["id"]]
                for q,n in enumerate(TASKS):
                    mode="changed" if g[q]!=other[q] else "invariant"
                    add(n+":"+axis+":"+mode,v[q] and w[q])
                add("joint:"+axis,all(v) and all(w))
    return dict(counts=dict(sorted(stats.items())),groups=dict(sorted(groups.items())),
                group_macro_joint=sum(x/y for x,y in groups.values())/len(groups))
def read(path):
    def strict(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON field")
            d[k]=v
        return d
    p={}
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict)
        if not isinstance(r,dict) or set(r)!={"id","answer"} or not isinstance(r["id"],str) or r["id"] in p or not isinstance(r["answer"],str):raise ValueError("prediction")
        p[r["id"]]=r["answer"]
    return p
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--split",choices=("train","dev","test"),required=True);a.add_argument("predictions");p=a.parse_args()
    print(json.dumps(score([r for r in rows() if r["split"]==p.split],read(p.predictions)),indent=2,sort_keys=True))
