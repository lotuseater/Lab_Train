"""Exact dev/test evaluator; semantic endpoints plus direction-sensitive change masks."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,gzip,json,re
from build import ROOT,LANGS,SPLITS,OPS,KIND,calc
BAD=object()
AXES=("group_id","language","case_index","shift","op","target","orientation")
FIELDS=("first","second","result")
def identity(r):return tuple(r[k] for k in AXES)
def parse_atom(s):
    if s=="?":return None
    if re.fullmatch(r"[+-]?[0-9]{1,12}",s):return int(s)
    return BAD
def parse(s):
    if not isinstance(s,str):raise ValueError("prediction must be text")
    p=s.split()
    return tuple(parse_atom(x) for x in p) if len(p)==3 else (BAD,)*3
def strict(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def read(path):
    d={}
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict)
        if not isinstance(r,dict) or set(r)!={"id","answer"} or not isinstance(r["id"],str) or not isinstance(r["answer"],str) or r["id"] in d:raise ValueError("prediction schema")
        d[r["id"]]=r["answer"]
    return d
def numeric_kind(v):
    return "invalid" if v is BAD else "undefined" if v is None else "zero" if v==0 else "nonzero"
def expected_exchange(g,h,op):
    changed=g[:2]!=h[:2];delta=g[2]!=h[2]
    if not changed:return "same_undefined" if None in g[:2] else "same_equal"
    if delta:return "changed_noncommutative"
    if None in g[:2]:return "changed_undefined_invariance"
    if op in ("+","*"):return "changed_commutative_invariance"
    return "changed_accidental_invariance"
def mask(g,h):return "".join("?" if a is BAD or b is BAD else str(int(a!=b)) for a,b in zip(g,h))
def score(rs,pred):
    ids={r["id"] for r in rs};ix={identity(r):r for r in rs}
    if len(ids)!=len(rs) or len(ix)!=len(rs) or set(pred)!=ids:raise ValueError("complete exact IDs required")
    gold={r["id"]:parse(r["answer"]) for r in rs};got={i:parse(v) for i,v in pred.items()}
    if any(BAD in g for g in gold.values()):raise ValueError("bad gold")
    d=defaultdict(lambda:[0,0]);groups=defaultdict(lambda:defaultdict(lambda:[0,0]));pairs=defaultdict(lambda:[0,0]);pgroups=defaultdict(lambda:defaultdict(lambda:[0,0]));matrices=defaultdict(Counter);conf=defaultdict(Counter);inv=Counter()
    def add(c,k,v):c[k][0]+=int(bool(v));c[k][1]+=1
    for r in rs:
        i=r["id"];g=gold[i];v=got[i];correct=tuple(a==b for a,b in zip(g,v))
        sel=all(correct[:2]);sv=BAD not in v[:2];rv=v[2] is not BAD
        consistent=(sv and rv and calc(r["op"],v[:2])==v[2])
        kind=r["case_a" if r["target"]==0 else "case_b"]
        tags=("all","lang:"+r["language"],"op:"+r["op"],"case:"+kind,"op:"+r["op"]+"/case:"+kind,
              "result:"+numeric_kind(g[2]),"orientation:"+str(r["orientation"]))
        flags=dict(first=correct[0],second=correct[1],result=correct[2],selection=sel,joint=all(correct),selection_valid=sv,result_valid=rv,
                   own_consistency=consistent,correct_result_wrong_selection=correct[2] and not sel,
                   correct_result_wrong_valid_consistent=correct[2] and sv and not sel and consistent,
                   correct_result_invalid_selection=correct[2] and not sv,wrong_selection_own_consistency=sv and not sel and consistent)
        if sel:flags["result_given_correct_selection"]=correct[2]
        elif sv:flags["result_given_wrong_valid_selection"]=correct[2]
        else:flags["result_given_invalid_selection"]=correct[2]
        for tag in tags:
            for f,yes in flags.items():add(d,tag+":"+f,yes)
        for f,yes in flags.items():add(groups[r["group_id"]],f,yes)
        for j,f in enumerate(FIELDS):conf[f][numeric_kind(g[j])+"->"+numeric_kind(v[j])]+=1
        inv["operand_zero"]+=0 in g[:2];inv["operand_equal_defined"]+=g[0] is not None and g[0]==g[1]
        inv["operand_opposite_defined"]+=g[0] is not None and g[1] is not None and g[0]==-g[1] and g[0]!=0
        inv["operand_undefined"]+=None in g[:2];inv["result_zero"]+=g[2]==0;inv["result_undefined"]+=g[2] is None
        k=identity(r)
        edges=[]
        for axis,x,y in (("orientation",0,1),("target",0,1),("shift",1,5),("language","en","uk")):
            if r[axis]==x:edges.append((axis,y))
        edges.extend(("op",op) for op in list(OPS)[list(OPS).index(r["op"])+1:])
        for axis,value in edges:
            kk=list(k);kk[AXES.index(axis)]=value;t=ix[tuple(kk)];h=gold[t["id"]];w=got[t["id"]]
            e=mask(g,h);o=mask(v,w);sc=g[:2]!=h[:2];rc=g[2]!=h[2]
            tags=[axis,axis+":selection_"+("changes" if sc else "invariant")+":result_"+("changes" if rc else "invariant")]
            if axis=="orientation":tags.append(axis+":"+expected_exchange(g,h,r["op"]));tags.append(axis+":op:"+r["op"])
            if axis=="shift":tags.append(axis+":foil_only" if r["target"]==0 else axis+":selected_changes")
            if axis=="op" and not rc:
                tags.append(axis+":coincident_scalar")
                tags.append(axis+":coincident_"+numeric_kind(g[2]))
            if axis=="op" and rc:tags.append(axis+":different_scalar")
            matrices[axis][e+"->"+o]+=1
            both=v==g and w==h;f=dict(mask_correct=e==o,full_pair_parse="?" not in o,both_joint=both,joint_endpoint_and_delta=both and e==o,
                                    both_selection=v[:2]==g[:2] and w[:2]==h[:2],both_result=v[2]==g[2] and w[2]==h[2],
                                    any_spillover=any(a=="0" and b=="1" for a,b in zip(e,o)),
                                    any_missed_change=any(a=="1" and b=="0" for a,b in zip(e,o)))
            for j,name in enumerate(FIELDS):
                f[name+":both_correct"]=v[j]==g[j] and w[j]==h[j]
            for tag in tags:
                for name,ok in f.items():add(pairs,tag+":"+name,ok)
            for name,ok in f.items():add(pgroups[r["group_id"]],axis+":"+name,ok)
    macro={f:sum(c[f][0]/c[f][1] for c in groups.values())/len(groups) for f in ("selection","result","joint","own_consistency")}
    return dict(rows=len(rs),inventory=inv,counts=d,groups=groups,group_macro=macro,pairs=pairs,pair_group=pgroups,transition_matrices=matrices,kind_confusion=conf,
                note="Finite strict arithmetic grammar, synthetic counterfactuals; a correct change mask is not semantic correctness. Group macro descriptive, not IID. Undefined is not zero.")
def load_split(s):
    return [json.loads(x) for l in LANGS for x in gzip.open(ROOT/f"{s}.{l}.jsonl.gz","rt")]
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("predictions");p.add_argument("--split",choices=SPLITS,required=True);a=p.parse_args()
    print(json.dumps(score(load_split(a.split),read(a.predictions)),sort_keys=True,indent=2))
