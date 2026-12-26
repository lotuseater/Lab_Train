"""Fixed synthetic controls only; never generate or inspect held test prompts."""
from collections import Counter
import json
from panel import build_panel,STORIES,CLARIFY,atom,arithmetic,original
from score_views import report
CASES=("gold","stale_trace","draft_trace","copy_as_latest","always_add","reverse_selected_gold_result",
       "false_scope_clarify","always_unknown","guess_scope","missing_scope_all_unknown")
def controls(panels,worlds,kind):
    pred={a:{} for a in panels};ori={}
    # Separate original prompts fixed to gold to expose non-equivalence; never a claimed
    # prior LLM prediction. Each synthetic arm is independent of this control.
    for rr in original().values():
        for r in rr.values():ori[r["id"]]=r["answer"]
    for w in worlds:
        vals=tuple(w["selected"]);op=w["operation"];rhs=w["result"];lang=w["language"]
        s=STORIES[w["group_id"],lang];aa,bb,cc,dd,repl=s["nums"][w["difficulty"]];init=((aa,bb),(cc,dd))
        x=vals;res=rhs;sup=rhs
        if kind=="stale_trace":x=init[w["scope"]];res=arithmetic(op,x)
        elif kind=="draft_trace":
            x=list(init[w["scope"]])
            if w["time"]=="current" and w["scope"]!=w["owner"]:x[w["slot"]]=repl if w["edit"]=="replace" else None
            x=tuple(x);res=arithmetic(op,x)
        elif kind=="copy_as_latest" and w["copy"]:
            x=init[w["scope"]];res=arithmetic(op,x)
        elif kind=="always_add":
            res=arithmetic("add",x);sup=res
        elif kind=="reverse_selected_gold_result":
            x=vals[::-1];res=rhs
        elif kind=="always_unknown":
            x=(None,None);res=None;sup=None
        pred["trace"][w["trace"]]=CLARIFY[lang] if kind=="false_scope_clarify" else " ".join(map(atom,(*x,res)))
        value=atom(sup)
        if w["supplied"] in pred["supplied"] and pred["supplied"][w["supplied"]]!=value:raise ValueError("dedup supplied inconsistent control")
        pred["supplied"][w["supplied"]]=value
        # Missing scope is one row for both explicit worlds; choose notebook A
        # for deliberately unjustified guessing, only once, not first loop order.
        if kind=="guess_scope":
            y=list(init[0])
            if w["time"]=="current" and w["owner"]==0:y[w["slot"]]=repl if w["edit"]=="replace" else None
            v=" ".join(map(atom,(*y,arithmetic(op,y))))
        elif kind in ("missing_scope_all_unknown","always_unknown"):v="? ? ?"
        else:v=CLARIFY[lang]
        if w["missing_scope"] in pred["missing_scope"] and pred["missing_scope"][w["missing_scope"]]!=v:raise ValueError("dedup absent scope control inconsistent")
        pred["missing_scope"][w["missing_scope"]]=v
    return pred,ori
def run():
    p,w=build_panel();out={}
    for kind in CASES:
        pred,ori=controls(p,w,kind);q=report(p,w,pred,ori)
        # Keep compact diagnostics with predeclared full auditable dimensions;
        # discard the repeated old frozen detail (gold score common to all arms).
        q["original_frozen_rows"]=q.pop("original_frozen_score")["counts"]["rows"]
        keep=("all:","withdrawal_applies:","defined:","draft_target:","signed_target:","copy:","pairs:","paired:","supplied_unique","missing_scope")
        q["counts"]={k:v for k,v in q["counts"].items() if k.startswith(keep)}
        out[kind]=q
    return dict(evidence_kind="synthetic_symbolic_controls_only",dev_original_rows=3072,derived_rows={k:len(v) for k,v in p.items()},
                world_language_pairs=len(w),unique_groups=len({x["group_id"] for x in w}),form_families=len({x["template"] for x in w}),
                unique_supplied_multiplicity=dict(sorted(Counter(Counter(x["supplied"] for x in w).values()).items())),
                derived_synthetic_predictions=sum(len(v) for v in p.values())*len(CASES),cases=out)
if __name__=="__main__":print(json.dumps(run(),separators=(",",":"),sort_keys=True))
