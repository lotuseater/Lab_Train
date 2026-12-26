"""Artificial oracle-content controls, not trained-model outputs."""
import itertools
from build import stories, possible, answer
from score import score

def control_predictions(rs,control):
    lookup={s["id"]:s for s in stories()}
    out={}
    for r in rs:
        s=lookup[r["group"]];variant=r["variant"];task=r["task"]
        p=possible(s["codes"],variant);f=s["fixed"]
        if control=="ignore_verified_updates":p=possible(s["codes"],"base")
        elif control=="treat_guess_as_verified" and variant=="guess":p=possible(s["codes"],"first_shared")
        elif control=="assert_one_alternative":p=p[:1]
        elif control=="wrong_fixed":f="O00"
        elif control=="cartesian_marginals":p=sorted(itertools.product(sorted({x for x,y in p}),sorted({y for x,y in p})))
        value=answer(p,f,task)
        if control=="only_joint_clarification" and task=="clarify" and len(p)>1:value=["both"]
        out[r["id"]]=value
    return out

NAMES=("gold","ignore_verified_updates","treat_guess_as_verified","assert_one_alternative","wrong_fixed","cartesian_marginals","only_joint_clarification")
def controls(rs):return {c:score(rs,control_predictions(rs,c)) for c in NAMES}
