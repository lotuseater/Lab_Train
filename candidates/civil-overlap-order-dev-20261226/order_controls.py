"""Prespecified symbolic controls, not LLM outputs."""
from collections import Counter
import json
from order_audit import rows,score,oracle,build,VARIANTS

CASES=("gold","last_A_in_presentation","first_A_in_presentation","stale_A","omit_B","omit_A","always_inconsistent","always_invalid")

def predict(r,kind):
    a,b,c,t=r["current"],r["other"],r["direct"],r["target"]
    if kind in ("last_A_in_presentation","first_A_in_presentation"):
        lines=r["prompt"].split("\n")[2:7]
        early=next(i for i,x in enumerate(lines) if "09:00" in x)
        late=next(i for i,x in enumerate(lines) if "11:00" in x)
        use_old=(early>late) if kind.startswith("last") else (early<late)
        if use_old:a=build.COMP[a]
    elif kind=="stale_A":a=build.COMP[a]
    elif kind=="omit_B":b=None
    elif kind=="omit_A":a=None
    elif kind=="always_inconsistent":return build.LABELS[r["language"]]["inconsistent"]
    elif kind=="always_invalid":return "not a specified label"
    return build.LABELS[r["language"]][oracle(a,b,c,t)]

def run():
    rs=rows()
    out={kind:score(rs,{r["id"]:predict(r,kind) for r in rs}) for kind in CASES}
    for kind in ("last_A_in_presentation","first_A_in_presentation"):
        x=out[kind]["counts"]
        assert x["order:chronological" if kind.startswith("last") else "order:reverse_chronological"]==[1152,1152]
        assert x["all_order_agreement"][0]<1152
    assert out["omit_B"]["counts"]["B_changed_pair"][0]==0
    assert out["omit_B"]["counts"]["stratum:both"][0]==0
    assert out["omit_A"]["counts"]["A_changed_pair"][0]==0
    assert out["always_inconsistent"]["counts"]["all_order_agreement"]==[1152,1152]
    assert out["always_invalid"]["counts"]["bilingual_agreement"][0]==0
    return dict(evidence_kind="synthetic_symbolic_only",base_rows=1152,groups=4,derived_rows=4608,
        generated_in_memory=True,model_inference=False,synthetic_predictions=len(rs)*len(CASES),
        variants=list(VARIANTS),strata_by_variant={o:dict(Counter(r["requirement"] for r in rs if r["variant"]==o)) for o in VARIANTS},
        cases=out)
if __name__=="__main__":print(json.dumps(run(),separators=(",",":"),sort_keys=True))
