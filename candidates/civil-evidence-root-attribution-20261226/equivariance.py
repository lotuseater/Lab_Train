"""Opt-in identifier-renaming diagnostics. Never append generated prompts to training."""
from itertools import permutations
from collections import defaultdict
from pathlib import Path
import argparse,json,gzip
from build import ROOT,SPLITS,ALL_ROOTS,load,response
from score import score,roots,KEYS,ROOT_KEYS,COUNTS
from inverse_check import check

def permutations_for(n,mode):
    a=ALL_ROOTS[:n]
    if mode=="cycle":return [a[1:]+a[:1]]
    if mode=="all":return ["".join(p) for p in permutations(a) if "".join(p)!=a]
    raise ValueError("mode")

def mapping(n,p):
    a=ALL_ROOTS[:n]
    if len(p)!=n or set(p)!=set(a):raise ValueError("not a bijection")
    return dict(zip(a,p))

def mapped_prediction(p,m):
    q={k:p[k] for k in KEYS[:3]}
    if all(k in p for k in ROOT_KEYS):
        for k in ROOT_KEYS:q[k]=sorted(m[x] for x in p[k])
    return q

def rename(r,p,f):
    n=r["nprimary"];m=mapping(n,p);x,y=r["swap"]
    # Explicit role-bearing positions only. Never globally replace the letter A:
    # it also occurs as an English indefinite article in narrative text.
    lines=r["prompt"].splitlines()
    uk=r["language"]=="uk"
    for i in range(n):
        prefix=f"Запис {i+1}, код автора " if uk else f"Record {i+1}, author code "
        line=lines[2+i]
        if not line.startswith(prefix):raise ValueError("record line")
        old,phrase=line[len(prefix):].split(": ",1)
        if old not in m:raise ValueError("root")
        lines[2+i]=prefix+m[old]+": "+phrase
    relay,amendment=f[10],f[11]
    if lines[2+n]!=relay.format(x=x,y=y):raise ValueError("relay line")
    aprefix=(f"{f[4]} — виправлення реєстру: " if uk else f"{f[4]} — register correction: ")
    if lines[3+n]!=aprefix+amendment.format(x=x,y=y):raise ValueError("amendment line")
    lines[2+n]=relay.format(x=m[x],y=m[y]);lines[3+n]=aprefix+amendment.format(x=m[x],y=m[y])
    q=dict(r, id=r["id"]+"--rename-"+p,case_id=r["case_id"]+"--rename-"+p,parent_id=r["id"],
        permutation=p,eval_only=True,swap=m[x]+m[y],prompt="\n".join(lines),**mapped_prediction(r,m))
    q["response"]=response(f,r["language"],q["label"],q["support_roots"],q["against_roots"])
    # Independently parse actual transformed text; original record order has not changed.
    check(q,f)
    return q

def variants(rows,mode):
    stories=load()
    return [rename(r,p,stories[r["group_id"],r["language"]][1]) for r in rows for p in permutations_for(r["nprimary"],mode)]

def evaluate(rows,renamed,base,changed):
    # The original scorer validates strict root sets and count fields; unequal
    # missing prediction sets cannot receive equivariance credit.
    a=score(rows,base);b=score(renamed,changed)
    byid={r["id"]:r for r in rows}
    buckets=defaultdict(list)
    for q in renamed:
        r=byid[q["parent_id"]];m=mapping(r["nprimary"],q["permutation"])
        p=base.get(r["id"]);z=changed.get(q["id"])
        def full(row,pred):
            return pred is not None and all(pred[k]==row[k] for k in KEYS[:3]) and roots(pred,row["nprimary"])==roots(row,row["nprimary"])
        equiv=False
        if p is not None and z is not None and roots(p,r["nprimary"]) is not None and roots(z,r["nprimary"]) is not None:
            expected=mapped_prediction(p,m)
            equiv=all(expected[k]==z[k] for k in KEYS[:3]) and roots(expected,r["nprimary"])==roots(z,r["nprimary"])
        both=full(r,p) and full(q,z)
        identity_changes=roots(r,r["nprimary"])!=roots(q,q["nprimary"])
        for key in ("all","changed_roots" if identity_changes else "invariant_roots",f"n={r['nprimary']}",f"group={r['group_id']}"):
            buckets[key].append((equiv,both))
    result={k:dict(total=len(v),equivariant=sum(x[0] for x in v),both_full_exact=sum(x[1] for x in v)) for k,v in sorted(buckets.items())}
    return dict(original=a,renamed=b,pairs=result)

def gold(r):return {k:r[k] for k in KEYS}
def controls(rows,mode):
    rr=variants(rows,mode);base={r["id"]:gold(r) for r in rows};orig={r["id"]:r for r in rows}
    renamed={r["id"]:gold(r) for r in rr}
    stale={r["id"]:gold(orig[r["parent_id"]]) for r in rr}
    unknown=dict(label="unknown",support_count=0,against_count=0,support_roots=[],against_roots=[])
    return dict(gold=evaluate(rows,rr,base,renamed),stale_ids=evaluate(rows,rr,base,stale),
        constant_unknown=evaluate(rows,rr,{r["id"]:unknown for r in rows},{r["id"]:unknown for r in rr}))
def readp(path):
    result={}
    for l in Path(path).read_text().splitlines():
        r=json.loads(l);i=r.pop("id")
        if i in result:raise ValueError("duplicate prediction")
        result[i]=r
    return result
def readrows(s):
    with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:return [json.loads(l) for l in f]
def main():
    p=argparse.ArgumentParser();p.add_argument("operation",choices=("generate","score","controls"))
    p.add_argument("--split",choices=SPLITS,default="test");p.add_argument("--mode",choices=("cycle","all"),default="cycle")
    p.add_argument("--original");p.add_argument("--renamed");a=p.parse_args();rows=readrows(a.split)
    if a.operation=="generate":
        for r in variants(rows,a.mode):print(json.dumps(dict(id=r["id"],prompt=r["prompt"]),ensure_ascii=False))
    elif a.operation=="controls":print(json.dumps(controls(rows,a.mode),indent=2,sort_keys=True))
    else:
        if not a.original or not a.renamed:raise ValueError("both prediction files required")
        print(json.dumps(evaluate(rows,variants(rows,a.mode),readp(a.original),readp(a.renamed)),indent=2,sort_keys=True))
if __name__=="__main__":main()
