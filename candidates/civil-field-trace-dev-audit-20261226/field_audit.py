"""Civil authorship/repair/ordinary booking diagnostic only, #206 dev rows."""
import argparse,gzip,json,sys
from collections import defaultdict,Counter
from common import ROOT,verify,read,complete,counter,add,macro
verify()
SRC=ROOT.parent/"civil-repair-access-20261226"
sys.path.insert(0,str(SRC))
from score import canonical,key,FIELDS,TASKS,AXES,score as frozen_score
from inverse_check import inverse
from build import answer,label
def dev_rows():
    rs=[]
    for l in ("en","uk"):
        r=[json.loads(x) for x in gzip.open(SRC/f"dev.{l}.jsonl.gz","rt")]
        if len(r)!=1152 or any(a["language"]!=l or a["split"]!="dev" for a in r):raise ValueError("not dev")
        rs+=r
    if len({r["id"] for r in rs})!=2304:raise ValueError("duplicate ids")
    for r in rs:
        if any(r[k]!=v for k,v in inverse(r["prompt"]).items()):raise ValueError("inverse drift")
    return rs
def gold(r):return r["label"],r["duty"],r["access"]
def mask(x,y):return "".join("?" if a is None or b is None else str(int(a!=b)) for a,b in zip(x,y))
def status(g,h,x,y):
    if x is None or y is None:return "unresolved"
    if g==h:
        if x!=y:return "spillover"
        return "preserved_correct" if x==g else "preserved_wrong"
    if x==g and y==h:return "changed_both_correct"
    if x==y:return "missed_change"
    return "changed_wrong_endpoint"
def broad(x):return "settled" if x in ("support","refute") else x
def truth_contract(axis,g,h):
    if axis=="copy" or axis=="attr":expected="000"
    elif axis=="role":expected="010"
    elif axis=="booking":expected="001"
    elif axis in ("a","b"):expected=("1" if g[0]!=h[0] else "0")+"00"
    elif axis=="target":expected=("1" if g[0]!=h[0] else "0")+"11"
    else:raise ValueError("axis")
    if mask(g,h)!=expected:raise ValueError("gold field intervention contract")
    return expected
def report(rs,pred):
    complete(rs,pred)
    idx={key(r):r for r in rs}
    if len(idx)!=len(rs):raise ValueError("duplicate world key")
    g={r["id"]:gold(r) for r in rs};p={r["id"]:canonical(r["language"],pred[r["id"]]) for r in rs}
    stats=defaultdict(counter);group=defaultdict(lambda:defaultdict(counter));tables=defaultdict(Counter);by_sub=defaultdict(counter);total=Counter()
    for r in rs:
        i=r["id"];k=key(r)
        for axis in AXES:
            j=FIELDS.index(axis)
            choices=range(r[axis]+1,3) if axis in ("a","b") else ((1,) if not r[axis] else ())
            for z in choices:
                kk=list(k);kk[j]=z;t=idx[tuple(kk)];ii=t["id"]
                x,y=g[i],g[ii];a,b=p[i],p[ii];expected=truth_contract(axis,x,y);seen=mask(a,b)
                total[axis]+=1;tables[axis][expected+"->"+seen]+=1
                # Broad transition stratum uses an unordered evidence pair, so
                # arbitrary axis orientation does not change reported grouping.
                subt="~".join(sorted((broad(x[0]),broad(y[0]))))
                flags=dict(mask_correct=expected==seen,full_pair_parse="?" not in seen,
                           both_triples_correct=a==x and b==y,
                           any_spillover=any(e=="0" and v=="1" for e,v in zip(expected,seen)),
                           any_missed_change=any(e=="1" and v=="0" for e,v in zip(expected,seen)),
                           possible_spillover=any(e=="0" and v in ("1","?") for e,v in zip(expected,seen)),
                           possible_missed_change=any(e=="1" and v in ("0","?") for e,v in zip(expected,seen)))
                if "?" not in seen:
                    flags["any_spillover_given_full_parse"]=flags["any_spillover"]
                    flags["any_missed_change_given_full_parse"]=flags["any_missed_change"]
                for q,f in enumerate(TASKS):
                    change=x[q]!=y[q];s=status(x[q],y[q],a[q],b[q]);kind="changed" if change else "invariant"
                    flags[f+":"+kind+":both_correct"]=a[q]==x[q] and b[q]==y[q]
                    flags[f+":"+kind+":coverage"]=s!="unresolved"
                    statuses=("unresolved","changed_both_correct","missed_change","changed_wrong_endpoint") if change else ("unresolved","spillover","preserved_correct","preserved_wrong")
                    for name in statuses:flags[f+":"+kind+":"+name]=s==name
                    if s!="unresolved":
                        flags[f+":"+kind+":known_"+("missed_change" if change else "spillover")]=s==("missed_change" if change else "spillover")
                for f,yes in flags.items():
                    add(stats[axis],f,yes);add(group[axis][r["group_id"]],f,yes)
                    add(by_sub[axis+":"+subt],f,yes)
                    add(by_sub[axis+":lang:"+r["language"]],f,yes)
    if sum(total.values())!=sum(sum(v.values()) for v in tables.values()):raise ValueError("edge count")
    summary={}
    for axis,gs in group.items():
        fields=sorted({f for d in gs.values() for f in d})
        summary[axis]={f:macro(gs,f) for f in fields}
    frozen=frozen_score(rs,pred)
    return dict(rows=len(rs),edges=total,transition_tables=tables,counts=stats,by_subgroup=by_sub,group_counts=group,macro=summary,
                frozen_counts=frozen["counts"],caveat="Dev-only auxiliary paired change audit. Unknown grammar not interpreted as stability or change. Masks within toy rules; no causal claim outside generated pairs; group macro/LOO descriptive.")
CASES=("gold","copy_majority","duty_from_author","deny_supported","preference_access","copy_spill_duty","booking_spill_duty","inverse_valid_labels","invalid_copy","always_unknown")
def predict(r,c):
    lab,duty,access=gold(r)
    if c=="copy_majority" and r["copy"] and r["a"]<2 and r["b"]<2 and r["a"]!=r["b"]:lab="support" if r["a"]==r["target"] else "refute"
    if c=="duty_from_author":duty=lab=="support"
    if c=="deny_supported":access=access and lab!="support"
    if c=="preference_access":access=r["attr"]==r["target"]
    if c=="copy_spill_duty" and r["copy"]:duty=not duty
    if c=="booking_spill_duty":duty=access
    if c=="inverse_valid_labels":
        lab={"support":"refute","refute":"support","open":"conflict","conflict":"open"}[lab];duty=not duty;access=not access
    if c=="always_unknown":lab="open"
    text=answer(r["language"],lab,duty,access)
    if c=="invalid_copy" and r["copy"]:text="invalid invalid invalid"
    return text
def run():
    rs=dev_rows();return dict(evidence_kind="synthetic_only",cases={k:report(rs,{r["id"]:predict(r,k) for r in rs}) for k in CASES})
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--controls",action="store_true");a.add_argument("--predictions");v=a.parse_args()
    if v.controls:
        if v.predictions:a.error("choose one")
        d=run()
    else:
        if not v.predictions:a.error("predictions required")
        d=report(dev_rows(),read(v.predictions))
    print(json.dumps(d,sort_keys=True,separators=(",",":")))
