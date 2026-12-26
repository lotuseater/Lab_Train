"""Separate strict same-trace selection/arithmetic and supplied arithmetic."""
import argparse,json,re
from collections import defaultdict,Counter
from pathlib import Path
from panel import build_panel,original,arithmetic,AXES,k,CLARIFY,ARM,old_canonical,verify_supplied
from score import parse_atom,score as frozen_score
BAD=object()
def strict(pairs):
    out={}
    for a,b in pairs:
        if a in out:raise ValueError("duplicate JSON key")
        out[a]=b
    return out
def read(path):
    rs={}
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict)
        if not isinstance(r,dict) or set(r)!={"id","answer"} or not isinstance(r["id"],str) or r["id"] in rs or not isinstance(r["answer"],str):raise ValueError("prediction schema")
        rs[r["id"]]=r["answer"]
    return rs
def complete(rows,pred):
    if set(pred)!={r["id"] for r in rows} or any(not isinstance(x,str) for x in pred.values()):raise ValueError("complete arm IDs required")
def parse_trace(lang,text):
    t=text.strip().casefold().split()
    if t==[CLARIFY[lang]]:return ("clarify",None,BAD)
    if len(t)!=3:return ("invalid",None,BAD)
    p,q,r=(parse_atom(x) for x in t)
    selected=(p[1],q[1]) if p[0] and q[0] else None
    result=r[1] if r[0] else BAD
    return ("triple",selected,result)
def parse_supplied(text):
    p=old_canonical("compute",text)
    return BAD if p is None else p[0]
def missing_category(lang,text):
    mode,selected,result=parse_trace(lang,text)
    if mode=="clarify":return "clarify"
    if mode=="triple" and selected is not None and result is not BAD:
        if selected==(None,None) and result is None:return "all_unknown"
        return "guessed_values"
    return "invalid"
def strata(w):
    return ["all","lang:"+w["language"],"operation:"+w["operation"],"difficulty:"+w["difficulty"],
            "copy:"+str(w["copy"]),"edit:"+w["edit"],"time:"+w["time"],
            "signed_target" if w["owner"]==w["scope"] else "draft_target",
            "withdrawal_applies" if None in w["selected"] else "defined",
            "signed_current_applies" if w["owner"]==w["scope"] and w["time"]=="current" else "signed_not_applicable",
            "form:"+w["template"]]
def matrix_summary(st):
    return {k:list(v) for k,v in sorted(st.items())}
def report(panels,worlds,pred,prior=None):
    for arm in ARM:complete(panels[arm],pred[arm])
    old=[r for z in original().values() for r in z.values()] if prior is not None else None
    if old is not None:complete(old,prior);oldscore=frozen_score(old,prior)
    stats=defaultdict(lambda:[0,0]);by_group=defaultdict(lambda:defaultdict(lambda:[0,0]));by_form=defaultdict(lambda:defaultdict(lambda:[0,0]))
    seen_missing=set();seen_sup=set();out={};category=Counter();by_missing_group=defaultdict(Counter)
    def add(st,n,ok):st[n][0]+=bool(ok);st[n][1]+=1
    for w in worlds:
        i=w["trace"];l=w["language"];gold=tuple(w["selected"]);rhs=w["result"];op=w["operation"]
        mode,vals,result=parse_trace(l,pred["trace"][i]);sup=parse_supplied(pred["supplied"][w["supplied"]])
        s_ok=vals==gold;r_ok=result is not BAD and result==rhs;sup_ok=sup is not BAD and sup==rhs
        consistent=vals is not None and result is not BAD and arithmetic(op,vals)==result
        flags={"trace_selection":s_ok,"trace_result":r_ok,"trace_joint":s_ok and r_ok,
               "trace_consistent_with_own_selection":consistent,"supplied_world_weighted":sup_ok,
               "trace_valid_selection":vals is not None,"trace_valid_result":result is not BAD,
               "false_scope_clarification":mode=="clarify","trace_full_grammar":mode=="triple" and vals is not None and result is not BAD}
        if s_ok:flags["trace_arithmetic_given_correct_selection"]=r_ok
        elif vals is not None:
            flags["trace_correct_result_given_wrong_selection"]=r_ok
            flags["trace_consistency_given_wrong_selection"]=consistent
        if rhs is None:
            flags["trace_missing_recall"]=r_ok;flags["supplied_missing_recall"]=sup_ok
        else:
            flags["trace_false_abstention"]=result is None;flags["supplied_false_abstention"]=sup is None
        if vals is not None:
            flags["trace_P"]=vals[0]==gold[0];flags["trace_Q"]=vals[1]==gold[1]
        else:flags.update(trace_P=False,trace_Q=False)
        if prior is not None:
            so=old_canonical("select",prior[w["old_select"]])==gold
            co=old_canonical("compute",prior[w["old_compute"]])==(rhs,)
            flags.update(original_selection=so,original_result=co,original_joint=so and co,
                         original_joint_to_trace_joint_gain=not(so and co) and s_ok and r_ok,
                         original_joint_to_trace_joint_loss=so and co and not(s_ok and r_ok))
            if so:flags["original_result_given_separate_correct_selection"]=co
            if so and s_ok:
                flags["same_selection_original_result"]=co;flags["same_selection_trace_result"]=r_ok
        for n,ok in flags.items():
            for group in strata(w):add(stats,group+":"+n,ok)
            add(by_group[w["group_id"]],n,ok);add(by_form[w["template"]],n,ok)
        # Same-world accuracy contrast (does not establish causal mediation).
        for a,b,n in ((r_ok,sup_ok,"trace_result__supplied"),(s_ok and r_ok,sup_ok,"trace_joint__supplied")):
            for name,u,v in (("both",True,True),("left_only",True,False),("right_only",False,True),("neither",False,False)):
                add(stats,"paired:"+n+":"+name,a==u and b==v)
        if w["supplied"] not in seen_sup:
            seen_sup.add(w["supplied"]);add(stats,"supplied_unique",sup_ok)
            add(stats,"supplied_unique:"+l,sup_ok)
        if w["missing_scope"] not in seen_missing:
            seen_missing.add(w["missing_scope"])
            c=missing_category(l,pred["missing_scope"][w["missing_scope"]]);category[c]+=1
            by_missing_group[w["group_id"]][c]+=1;add(stats,"missing_scope_clarification",c=="clarify")
            add(stats,"missing_scope_clarification:"+l,c=="clarify")
        out[k(w)]=(w,s_ok,r_ok,consistent,vals,result)
    # Pair on exact source axes, including scope, owner and archived copy.
    for ident,(w,s_ok,r_ok,consistent,vals,result) in out.items():
        for axis,left,right in (("owner",0,1),("scope",0,1),("copy",False,True),("time","early","current"),("edit","replace","withdraw"),
                                ("slot",0,1),("difficulty","small","large"),("language","en","uk")):
            if w[axis]!=left:continue
            kk=list(ident);kk[AXES.index(axis)]=right;t,ss,rr,cc,vv,rv=out[tuple(kk)]
            sg=w["selected"]!=t["selected"];cg=w["result"]!=t["result"]
            add(stats,"pairs:"+axis+":selection:"+("changed" if sg else "invariant"),s_ok and ss)
            add(stats,"pairs:"+axis+":result:"+("changed" if cg else "invariant"),r_ok and rr)
            add(stats,"pairs:"+axis+":joint",s_ok and r_ok and ss and rr)
            if axis=="language":
                add(stats,"bilingual:selection_known_agreement",vals is not None and vv is not None and vals==vv)
                add(stats,"bilingual:result_known_agreement",result is not BAD and rv is not BAD and result==rv)
    # Distinct absent-scope vs supplied undefined operand; not weighted by two possible scopes.
    if len(seen_missing)!=len(panels["missing_scope"]) or len(seen_sup)!=len(panels["supplied"]):raise ValueError("unmapped derived rows")
    macro={}
    for n in ("trace_selection","trace_result","trace_joint","supplied_world_weighted","trace_arithmetic_given_correct_selection"):
        vals=[(g,d[n][0]/d[n][1]) for g,d in by_group.items() if n in d and d[n][1]]
        if not vals:macro[n]={"groups":0,"macro":None,"leave_one_group_out_range":None};continue
        v=[x[1] for x in vals];loo=[(sum(v)-x)/(len(v)-1) for x in v] if len(v)>1 else []
        macro[n]=dict(groups=len(v),macro=sum(v)/len(v),leave_one_group_out_range=[min(loo),max(loo)] if loo else None)
    return dict(arm_sizes={a:len(panels[a]) for a in ARM},worlds=len(worlds),counts=matrix_summary(stats),
                missing_scope_categories=dict(category),missing_scope_by_group={g:dict(v) for g,v in sorted(by_missing_group.items())},
                per_group={g:matrix_summary(v) for g,v in sorted(by_group.items())},per_form={g:matrix_summary(v) for g,v in sorted(by_form.items())},
                descriptive_group_macro=macro,original_frozen_score=oldscore if old is not None else None)
def main():
    p=argparse.ArgumentParser()
    for a in ARM:p.add_argument("--"+a.replace("_","-"),required=True)
    p.add_argument("--original");a=p.parse_args();panels,w=build_panel()
    print(json.dumps(report(panels,w,{k:read(getattr(a,k)) for k in ARM},read(a.original) if a.original else None),indent=2,sort_keys=True))
if __name__=="__main__":main()
