"""Subdivide #207 same-trace diagnostics; never read held train/test row files."""
import argparse,json,sys
from collections import defaultdict,Counter
from common import ROOT,verify,read,complete,counter,add,macro
verify()
sys.path.insert(0,str(ROOT.parent/"civil-notebook-mechanism-dev-20261226"))
from panel import build_panel,arithmetic,atom
from score_views import parse_trace,parse_supplied,BAD
from controls import controls
OP=("add","sub","mul")
def cases(op,vals):
    p,q=vals
    category="undefined" if None in vals else "commutative" if op in ("add","mul") else "sub_equal" if p==q else "sub_distinct"
    return category
def kinds(w):
    v=tuple(w["selected"]);op=w["operation"];r=w["result"]
    defined=None not in v
    # Explicit disjoint exchange class, plus overlapping edge-case indicators.
    out=["all","lang:"+w["language"],"op:"+op,"exchange:"+cases(op,v),"op:"+op+"/exchange:"+cases(op,v)]
    if defined:
        out += ["defined","op:"+op+"/defined","equal_operands" if v[0]==v[1] else "distinct_operands",
                "zero_operand" if 0 in v else "nonzero_operands","zero_result" if r==0 else "nonzero_result"]
    else:out+=["undefined","op:"+op+"/undefined"]
    return out
def evaluate(panels,worlds,trace,supplied):
    complete(panels["trace"],trace);complete(panels["supplied"],supplied)
    summaries=defaultdict(counter);groups=defaultdict(counter);sup_unique={};parts=Counter()
    for w in worlds:
        y=tuple(w["selected"]);op=w["operation"];rhs=w["result"]
        mode,vals,res=parse_trace(w["language"],trace[w["trace"]]);sup=parse_supplied(supplied[w["supplied"]])
        selection_valid=vals is not None;rv=res is not BAD;sv=sup is not BAD
        sel=selection_valid and vals==y;correct=rv and res==rhs
        coherent=selection_valid and rv and arithmetic(op,vals)==res
        # Partition all trace outputs, including invalid scalar/selection; do not infer
        # faithful derivation from even a fully consistent wrong trace.
        state=("joint_correct" if sel and correct else
               "correct_scalar_wrong_selection_consistent" if correct and selection_valid and coherent else
               "correct_scalar_wrong_selection_inconsistent" if correct and selection_valid else
               "correct_scalar_invalid_selection" if correct else
               "wrong_scalar_correct_selection" if rv and sel else
               "wrong_scalar_wrong_selection_consistent" if rv and selection_valid and coherent else
               "wrong_scalar_wrong_selection_inconsistent" if rv and selection_valid else
               "wrong_scalar_invalid_selection" if rv else
               "invalid_scalar_correct_selection" if sel else
               "invalid_scalar_wrong_valid_selection" if selection_valid else "invalid_scalar_invalid_selection")
        parts[state]+=1
        flags=dict(selection_correct=sel,result_correct=correct,joint_correct=sel and correct,selection_valid=selection_valid,
          scalar_valid=rv,trace_valid=selection_valid and rv and mode=="triple",own_consistency=coherent,
          correct_scalar_invalid_selection=correct and not selection_valid,correct_scalar_wrong_valid_selection=correct and selection_valid and not sel,
          wrong_selection_consistent=selection_valid and not sel and coherent,
          wrong_selection_consistent_correct_scalar=selection_valid and not sel and coherent and correct,
          correct_scalar_without_correct_selection=correct and not sel,
          supplied_world_correct=sv and sup==rhs,supplied_world_valid=sv)
        if sel:flags["scalar_given_correct_selection"]=correct
        elif selection_valid:flags["scalar_given_wrong_valid_selection"]=correct;flags["consistency_given_wrong_valid_selection"]=coherent
        else:flags["scalar_given_invalid_selection"]=correct
        if selection_valid and vals==y[::-1] and vals!=y:flags["scalar_given_reversed_wrong_selection"]=correct;flags["own_consistency_given_reversed_wrong_selection"]=coherent
        for k in kinds(w):
            d=summaries[k]
            for field,yes in flags.items():add(d,field,yes)
            add(d,"partition:"+state,True)
        for f,yes in flags.items():add(groups[w["group_id"]],f,yes)
        ident=w["supplied"];meta=(op,y,rhs,w["language"])
        if ident in sup_unique and sup_unique[ident]["meta"]!=meta:raise ValueError("inconsistent unique supplied task")
        q=sup_unique.setdefault(ident,dict(meta=meta,correct=sv and sup==rhs,valid=sv,multiplicity=0));q["multiplicity"]+=1
    unique=defaultdict(counter);mult=Counter()
    for v in sup_unique.values():
        op,vals,rhs,lang=v["meta"];mult[v["multiplicity"]]+=1
        tags=("all","lang:"+lang,"op:"+op,"exchange:"+cases(op,vals),"op:"+op+"/exchange:"+cases(op,vals))
        for t in tags:
            for f in ("correct","valid"):add(unique[t],f,v[f])
    # Explicit zeros for structurally absent accidental numerical cases.
    inventory={k:summaries[k]["result_correct"][1] if k in summaries else 0 for k in
               ("defined","undefined","equal_operands","distinct_operands","zero_operand","nonzero_operands","zero_result","nonzero_result","exchange:sub_equal","exchange:sub_distinct","exchange:commutative")}
    partnames=["joint_correct","correct_scalar_wrong_selection_consistent","correct_scalar_wrong_selection_inconsistent","correct_scalar_invalid_selection",
               "wrong_scalar_correct_selection","wrong_scalar_wrong_selection_consistent","wrong_scalar_wrong_selection_inconsistent","wrong_scalar_invalid_selection",
               "invalid_scalar_correct_selection","invalid_scalar_wrong_valid_selection","invalid_scalar_invalid_selection"]
    # Convert sparse partition counts in each stratum to a common denominator.
    for d in summaries.values():
        n=d["result_correct"][1]
        for state in partnames:d["partition:"+state]=[d.get("partition:"+state,[0,0])[0],n]
        if sum(d["partition:"+s][0] for s in partnames)!=n:raise ValueError("partition mismatch")
    return dict(worlds=len(worlds),partition={k:parts[k] for k in partnames},inventory=inventory,strata=summaries,groups=groups,
                macro={f:macro(groups,f) for f in ("joint_correct","selection_correct","result_correct","own_consistency","scalar_given_correct_selection","scalar_given_wrong_valid_selection")},
                unique_supplied=unique,unique_supplied_count=len(sup_unique),unique_supplied_multiplicity=mult,
                caveat="Dev diagnostic, not new independent examples, no causal mediation; wrong/incomplete trace can have correct scalar. Group/LOO descriptive, not IID confidence.")
def control_predictions(p,w,kind):
    base=kind if kind in ("gold","stale_trace","draft_trace","copy_as_latest","always_add","reverse_selected_gold_result","always_unknown") else "gold"
    pred,_=controls(p,w,base)
    for x in w:
        a,b=x["selected"];r=x["result"]
        if kind=="reverse_own_result":pred["trace"][x["trace"]]=" ".join(map(atom,(b,a,arithmetic(x["operation"],(b,a)))))
        if kind=="bad_slots_gold":pred["trace"][x["trace"]]="bad bad "+atom(r)
        if kind=="gold_slots_bad_scalar":pred["trace"][x["trace"]]=" ".join((atom(a),atom(b),"bad"))
    return pred
CASES=("gold","stale_trace","draft_trace","copy_as_latest","always_add","reverse_selected_gold_result","reverse_own_result","bad_slots_gold","gold_slots_bad_scalar","always_unknown")
def run():
    p,w=build_panel();d={}
    for k in CASES:
        v=control_predictions(p,w,k);d[k]=evaluate(p,w,v["trace"],v["supplied"])
    return dict(evidence_kind="synthetic_only",cases=d)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--controls",action="store_true");a.add_argument("--trace");a.add_argument("--supplied");v=a.parse_args()
    if v.controls:
        if v.trace or v.supplied:a.error("choose controls or prediction files")
        d=run()
    else:
        if not(v.trace and v.supplied):a.error("complete both arms")
        p,w=build_panel();d=evaluate(p,w,read(v.trace),read(v.supplied))
    print(json.dumps(d,sort_keys=True,separators=(",",":")))
