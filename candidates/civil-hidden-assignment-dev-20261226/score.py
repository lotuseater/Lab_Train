"""Exact three-field output and paired premise-disclosure metrics."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,argparse
from panel import build_panel,U,NA,STATUS,HIDDEN
BAD="INVALID"
def parse(a):
    if not isinstance(a,str):raise ValueError("not text")
    s=a.split()
    if len(s)!=3:return (BAD,)*3
    return tuple(x if x in (U,NA) else int(x) if re.fullmatch(r"[+-]?[0-9]{1,12}",x) else BAD for x in s)
def typ(x):return "unresolved" if x==U else "undefined" if x==NA else "invalid" if x==BAD else "numeric"
def read(path):
    out={}
    for l in Path(path).read_text().splitlines():
        r=json.loads(l)
        if set(r)!={"id","answer"} or not isinstance(r["id"],str) or not isinstance(r["answer"],str) or r["id"] in out:raise ValueError("prediction schema")
        out[r["id"]]=r["answer"]
    return out
def score(rs,edges,pred):
    ids={r["id"] for r in rs}
    if set(pred)!=ids or len(ids)!=len(rs):raise ValueError("incomplete or unknown IDs")
    gold={r["id"]:parse(r["answer"]) for r in rs};got={i:parse(x) for i,x in pred.items()}
    counts=defaultdict(Counter); conf=defaultdict(Counter);pairs=defaultdict(Counter)
    for r in rs:
        id=r["id"];a=gold[id];b=got[id];f=tuple(x==y for x,y in zip(a,b));vis="".join("s" if x==STATUS else "h" if x==HIDDEN else "n" if x==NA else "v" for x in r["ordered"])
        tags=("all","lang="+r["language"],"group="+r["group_id"],"op="+r["op"],"visibility="+vis,"result="+typ(a[2]))
        c=Counter(rows=1,first=int(f[0]),second=int(f[1]),result=int(f[2]),selection=int(all(f[:2])),joint=int(all(f)),valid=int(BAD not in b))
        if r["states"]==(STATUS,STATUS):c.update(fully_hidden=1,fully_hidden_joint=int(all(f)))
        for i,(x,y) in enumerate(zip(a,b)):
            name=("first","second","result")[i];conf[name][typ(x)+"->"+typ(y)]+=1
            c[name+"_unresolved_gold"]+=int(x==U)
            c[name+"_false_resolution"]+=int(x==U and y!=U and y!=BAD)
            c[name+"_false_resolution_numeric"]+=int(x==U and isinstance(y,int))
            c[name+"_false_resolution_undefined"]+=int(x==U and y==NA)
            c[name+"_determinate_gold"]+=int(x!=U)
            c[name+"_false_unresolved"]+=int(x!=U and y==U)
            c[name+"_undefined_gold"]+=int(x==NA)
            c[name+"_undefined_as_unresolved"]+=int(x==NA and y==U)
            c[name+"_invalid"]+=int(y==BAD)
        for tag in tags:counts[tag].update(c)
    for tag,i,j in edges:
        a,b=gold[i],gold[j];u,v=got[i],got[j];valid=BAD not in u+v
        em=tuple(x!=y for x,y in zip(a,b));om=tuple(x!=y for x,y in zip(u,v));both=a==u and b==v
        z=Counter(pairs=1,valid=int(valid),mask_correct=int(valid and em==om),joint_endpoints=int(both),endpoint_and_mask=int(both and em==om),both_result=int(a[2]==u[2] and b[2]==v[2]),both_selection=int(a[:2]==u[:2] and b[:2]==v[:2]))
        for n,x,y,p,q in zip(("first","second","result"),a,b,u,v):
            # Transition type and value direction when both numeric, distinct U vs ?.
            def step(x,y):
                return ("numeric",y-x) if isinstance(x,int) and isinstance(y,int) else (typ(x),typ(y))
            z[n+"_transition_correct"]+=int(BAD not in (p,q) and step(x,y)==step(p,q))
            z[n+"_invariant"]+=int(x==y)
            z[n+"_spillover"]+=int(x==y and BAD not in (p,q) and p!=q)
            if tag=="reveal":
                resolves=x==U and y!=U;z[n+"_resolution_edges"]+=int(resolves)
                z[n+"_resolution_endpoints"]+=int(resolves and p==x and q==y)
                z[n+"_missed_resolution"]+=int(resolves and q==U)
                z[n+"_premature_resolution"]+=int(resolves and p not in (U,BAD))
        for t in (tag,tag+(":result_invariant" if a[2]==b[2] else ":result_changed")):pairs[t].update(z)
    return {"rows":len(rs),"counts":dict(counts),"confusion":dict(conf),"pairs":dict(pairs)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");a=p.parse_args();rs,e,_=build_panel();print(json.dumps(score(rs,e,read(a.predictions)),sort_keys=True,indent=2))
