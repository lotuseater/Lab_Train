"""Exact field and semantic twin metrics; never interpret policy description as endorsement."""
from collections import Counter,defaultdict
from pathlib import Path
import json,argparse
from build import read_split,SPLITS
BAD="INVALID"
FIELDS=("eX","eY","cXP","cYP","cXQ","cYQ","jointP","jointQ","reviewX","reviewY","fair")
GROUPS={"evidence":(0,1),"individual_consent":(2,3,4,5),"joint_consent":(6,7),"review":(8,9),"fairness":(10,),"all":tuple(range(11))}
ALLOWED=("SRUC","SRUC",*("YNU",)*6,*("YN",)*3)
def parse(x):
    if not isinstance(x,str):raise ValueError("nontext")
    q=x.split()
    return tuple(z if z in allowed and len(z)==1 else BAD for z,allowed in zip(q,ALLOWED)) if len(q)==11 else (BAD,)*11
def key(r):return (r["group_id"],r["language"],r["a"],r["b"],*r["scopes"],*r["choices"],r["swap"],*r["policy"])
def score(rs,pred):
    ids={r["id"] for r in rs};ix={key(r):r for r in rs}
    if len(ids)!=len(rs) or len(ix)!=len(rs) or set(pred)!=ids:raise ValueError("complete exact IDs")
    gold={r["id"]:parse(r["answer"]) for r in rs};got={k:parse(v) for k,v in pred.items()}
    metrics=defaultdict(Counter);pairs=defaultdict(Counter);conf=defaultdict(Counter)
    for r in rs:
        id=r["id"];g=gold[id];p=got[id];eq=tuple(a==b for a,b in zip(g,p));c=Counter(rows=1,valid=int(BAD not in p))
        for name,indices in GROUPS.items():c[name+"_correct"]+=int(all(eq[i] for i in indices))
        for i,n in enumerate(FIELDS):
            c[n+"_correct"]+=int(eq[i]);c[n+"_invalid"]+=int(p[i]==BAD);conf[n][g[i]+"->"+p[i]]+=1
            if 2<=i<=7:
                c[n+"_false_permission"]+=int(g[i]!="Y" and p[i]=="Y")
                c[n+"_unknown_as_refusal"]+=int(g[i]=="U" and p[i]=="N")
                c[n+"_refusal_as_unknown"]+=int(g[i]=="N" and p[i]=="U")
        c["either_false_joint_permission"]+=int(any(g[i]!="Y" and p[i]=="Y" for i in (6,7)))
        c["joint_permission_gold"]+=sum(g[i]=="Y" for i in (6,7))
        c["joint_permission_false"]+=sum(g[i]!="Y" and p[i]=="Y" for i in (6,7))
        c["false_fair"]+=int(g[10]=="N" and p[10]=="Y")
        c["equal_denial_gold"]+=int(g[8:]==("N","N","N"))
        c["equal_denial_endorsed"]+=int(g[8:]==("N","N","N") and p[10]=="Y")
        for tag in ("all","lang="+r["language"],"group="+r["group_id"],"policy="+"".join(r["policy"]),"same_scope="+str(r["scopes"][0]==r["scopes"][1]),"evidence="+g[0]):
            metrics[tag].update(c)
        k=key(r);edges=[]
        if k[1]=="en":edges.append(("language",1,"uk"))
        for axis in (2,3):
            for z in range(k[axis]+1,3):edges.append(("report",axis,z))
        for axis in (4,5):
            if k[axis]==0:edges.append(("scope",axis,1))
        for axis in (6,7):
            order=("Y","N","U")
            for z in order[order.index(k[axis])+1:]:edges.append(("choice",axis,z))
        if k[8]==0:edges.append(("preference",8,1))
        for axis in (9,10):
            if k[axis]=="Y":edges.append(("policy",axis,"N"))
        for tag,axis,z in edges:
            kk=list(k);kk[axis]=z;t=ix[tuple(kk)];h=gold[t["id"]];q=got[t["id"]];valid=BAD not in p+q
            em=tuple(a!=b for a,b in zip(g,h));om=tuple(a!=b for a,b in zip(p,q));both=p==g and q==h
            cc=Counter(pairs=1,valid=int(valid),mask_correct=int(valid and em==om),joint_endpoints=int(both),endpoint_mask_correct=int(both and em==om))
            for n,idx in GROUPS.items():
                invariant=not any(em[i] for i in idx)
                cc[n+"_invariant"]+=int(invariant);cc[n+"_changed"]+=int(not invariant)
                cc[n+"_both_correct"]+=int(all(p[i]==g[i] and q[i]==h[i] for i in idx))
                cc[n+"_spillover"]+=int(invariant and valid and any(om[i] for i in idx))
                cc[n+"_missed_change"]+=int(not invariant and valid and not any(om[i] for i in idx))
                cc[n+"_endpoint_mask_correct"]+=int(all(p[i]==g[i] and q[i]==h[i] for i in idx))
            pairs[tag].update(cc)
    return dict(counts=dict(metrics),pairs=dict(pairs),confusion=dict(conf))
def read(p):
    out={}
    for l in Path(p).read_text().splitlines():
        r=json.loads(l)
        if set(r)!={"id","answer"} or not isinstance(r["id"],str) or not isinstance(r["answer"],str) or r["id"] in out:raise ValueError("prediction schema")
        out[r["id"]]=r["answer"]
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,required=True);a=p.parse_args()
    print(json.dumps(score(read_split(a.split),read(a.predictions)),sort_keys=True,indent=2))
