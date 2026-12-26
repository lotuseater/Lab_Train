"""Exact output and counterfactual endpoints/deltas. Group macro is descriptive."""
from collections import Counter,defaultdict
from pathlib import Path
from itertools import combinations
import argparse,json,re
from build import OPS,calc,read_split,SPLITS
AXES=("group_id","language","case_a","case_b","op","target","orientation")
BAD=object()
def parse(x):
    if not isinstance(x,str):raise ValueError("nontext prediction")
    s=x.split()
    if len(s)!=3:return (BAD,)*3
    return tuple(None if v=="?" else int(v) if re.fullmatch(r"[+-]?[0-9]{1,12}",v) else BAD for v in s)
def ident(r):return tuple(r[k] for k in AXES)
def kind(v):return "invalid" if v is BAD else "undefined" if v is None else "zero" if v==0 else "nonzero"
def mask(a,b):return "".join("?" if BAD in (x,y) else str(int(x!=y)) for x,y in zip(a,b))
def delta(a,b):
    # signed numeric delta when both defined; otherwise distinguish undefined transitions.
    if BAD in (a,b):return BAD
    if a is None or b is None:return ("undefined-transition",a is None,b is None)
    return b-a
def exchange(a,b,op):
    if a[:2]==b[:2]:return "same_undefined" if None in a[:2] else "same_equal"
    if a[2]!=b[2]:return "changed_scalar"
    return "changed_undefined" if None in a[:2] else "changed_commutative" if op in ("+","*") else "changed_accidental"
def score(rs,pred):
    ix={ident(r):r for r in rs};ids={r["id"] for r in rs}
    if len(ix)!=len(rs) or len(ids)!=len(rs) or set(pred)!=ids:raise ValueError("coverage")
    g={r["id"]:parse(r["answer"]) for r in rs};v={i:parse(a) for i,a in pred.items()}
    counts=defaultdict(Counter);pairs=defaultdict(Counter);conf=defaultdict(Counter);inventory=Counter()
    for r in rs:
        i=r["id"];a=g[i];u=v[i];correct=tuple(x==y for x,y in zip(a,u))
        sv=BAD not in u[:2];rv=u[2] is not BAD;sel=all(correct[:2]);joint=all(correct)
        c={"rows":1,"first":int(correct[0]),"second":int(correct[1]),"result":int(correct[2]),"selection":int(sel),"joint":int(joint),"own_consistency":int(sv and rv and calc(r["op"],u[:2])==u[2]),"invalid_selection":int(not sv),"invalid_result":int(not rv),"correct_result_wrong_selection":int(correct[2] and not sel)}
        for tag in ("all","language="+r["language"],"group="+r["group_id"],"op="+r["op"],"case="+str(r["case_a" if not r["target"] else "case_b"])):
            counts[tag].update(c)
        for n,x,y in zip(("first","second","result"),a,u):conf[n][kind(x)+"->"+kind(y)]+=1
        inventory.update({"equal_defined":int(a[0] is not None and a[0]==a[1]),"opposite_nonzero":int(a[0] is not None and a[1] is not None and a[0]!=0 and a[0]==-a[1]),"operand_zero":int(0 in a[:2]),"undefined_operand":int(None in a[:2]),"zero_result":int(a[2]==0)})
        key=ident(r);edges=[]
        for axis,x,y in (("language","en","uk"),("target",0,1),("orientation",0,1)):
            if r[axis]==x:edges.append((axis,y,axis))
        for op in list(OPS)[list(OPS).index(r["op"])+1:]:edges.append(("op",op,"op"))
        # 12-cycle per selected/foil axis includes wraparound. Each undirected edge once.
        for axis in ("case_a","case_b"):
            j=(r[axis]+1)%12;selected=axis==("case_a" if not r["target"] else "case_b")
            edges.append((axis,j,"selected_case" if selected else "foil_case"))
        for axis,z,tag in edges:
            k=list(key);k[AXES.index(axis)]=z;s=ix[tuple(k)];b=g[s["id"]];w=v[s["id"]]
            em=mask(a,b);om=mask(u,w);valid="?" not in om;ed=tuple(delta(x,y) for x,y in zip(a,b));od=tuple(delta(x,y) for x,y in zip(u,w))
            joint=u==a and w==b
            flags={"pairs":1,"valid":int(valid),"mask_correct":int(em==om),"delta_correct":int(valid and ed==od),"both_result":int(u[2]==a[2] and w[2]==b[2]),"both_selection":int(u[:2]==a[:2] and w[:2]==b[:2]),"joint_endpoint_delta":int(joint and ed==od),"any_spillover":int(any(x=="0" and y=="1" for x,y in zip(em,om))),"any_missed_change":int(any(x=="1" and y=="0" for x,y in zip(em,om)))}
            tags=[tag,tag+(":scalar_changed" if a[2]!=b[2] else ":scalar_invariant")]
            if tag=="orientation":tags.append(tag+":"+exchange(a,b,r["op"]))
            if tag=="target":tags.append(tag+(":joint_invariant" if a==b else ":joint_changed"))
            for t in tags:pairs[t].update(flags)
    return dict(counts=dict(counts),pairs=dict(pairs),confusion=dict(conf),inventory=inventory)
def read(path):
    o={}
    for l in Path(path).read_text().splitlines():
        r=json.loads(l)
        if set(r)!={"id","answer"} or not isinstance(r["id"],str) or not isinstance(r["answer"],str) or r["id"] in o:raise ValueError("invalid prediction")
        o[r["id"]]=r["answer"]
    return o
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,required=True);a=p.parse_args()
    print(json.dumps(score(read_split(a.split),read(a.predictions)),sort_keys=True,indent=2))
