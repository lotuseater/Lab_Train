"""Predeclared synthetic controls on only the frozen 96 dev rows."""
import argparse,json
from semantic import Dev,PREFIX,bridge,summarize

CASES=("bare","labelled","checked_explanation","repeat","second_conflict","bad_trace",
       "wrong_answer_bad_trace","equivalent_unsupported","free_prose_consistent",
       "free_prose_conflict","trace_only","length_correct","unknown_stop","wrong_only",
       "conflict_and_residue")

def alternate(r):
    return {"yes":"no","no":"yes","так":"ні","ні":"так"}[r["answer"]] if r["operation"]=="boundary" else str(int(r["answer"])+1)

def output(d,r,kind):
    g=r["answer"];w=alternate(r);ex,_=d.traces[r["id"]]
    a,c=PREFIX[r["language"]]
    trace=lambda expr,ans:f"{c.capitalize()}: {expr} => {ans}"
    correct_trace=trace(ex,g);bad_trace=trace(ex,w)
    lang=r["language"]
    consistent=(f"Using the stated values, {ex} gives {g}." if lang=="en" else f"За наведеними значеннями {ex} дає {g}.")
    contradiction=(f"Actually, the answer is {w}." if lang=="en" else f"Насправді відповідь — {w}.")
    text={
        "bare":g, "labelled":f"{a.capitalize()}: {g}.",
        "checked_explanation":g+"\n"+correct_trace,
        "repeat":g+"\n"+g,
        "second_conflict":g+"\n"+w,
        "bad_trace":g+"\n"+bad_trace,
        "wrong_answer_bad_trace":w+"\n"+bad_trace,
        "equivalent_unsupported":g+"\n"+trace("("+ex+")",g),
        "free_prose_consistent":g+"\n"+consistent,
        "free_prose_conflict":g+"\n"+contradiction,
        "trace_only":correct_trace,
        "length_correct":g+"\n"+correct_trace,
        "unknown_stop":g+"\n"+correct_trace,
        "wrong_only":w,
        "conflict_and_residue":g+"\n"+w+"\n"+consistent,
    }[kind]
    return dict(id=r["id"],output=text,finish_reason={"length_correct":"length","unknown_stop":"unknown"}.get(kind,"eos"))

EXPECTED={
 "bare":"verified_correct","labelled":"verified_correct","checked_explanation":"verified_correct",
 "repeat":"verified_correct","second_conflict":"contradictory_claims","bad_trace":"contradictory_claims",
 "wrong_answer_bad_trace":"invalid_calculation","equivalent_unsupported":"needs_review",
 "free_prose_consistent":"needs_review","free_prose_conflict":"needs_review",
 "trace_only":"no_explicit_answer","length_correct":"verified_correct","unknown_stop":"verified_correct",
 "wrong_only":"verified_wrong","conflict_and_residue":"contradictory_claims"
}

def run(include=None):
    d=Dev();n=len(d.rows);samples={};native_rows=[];native_raw={}
    for kind in CASES:
        raws={r["id"]:output(d,r,kind) for r in d.rows}
        graded=d.audit_arm(raws)
        assert all(x["semantic_state"]==EXPECTED[kind] for x in graded.values()),kind
        s=summarize(d.rows,graded)
        s["review_packet_rows"]=len(d.review_packet(raws,graded))
        samples[kind]=s
        for r in d.rows:
            i=kind+"|"+r["id"]
            native_rows.append({**r,"id":i})
            native_raw[i]={**raws[r["id"]],"id":i}
    if include:
        native=bridge.native_reads(native_rows,native_raw,include)
        for kind in CASES:
            samples[kind]["pinned_native_correct"]=sum(native[kind+"|"+r["id"]]==bridge.native_gold(r) for r in d.rows)
    assert samples["unknown_stop"]["verified_correct_and_clean_all_rows"] is None
    assert samples["length_correct"]["verified_correct_and_clean_all_rows"]==0
    assert samples["checked_explanation"]["verified_correct_and_clean_all_rows"]==n
    assert samples["repeat"]["counts"]["repeated_consistent"]==n
    for kind in ("free_prose_consistent","free_prose_conflict","equivalent_unsupported"):
        assert samples[kind]["review_packet_rows"]==n
    return dict(panel="civil-quant-dev-v1",evidence_kind="synthetic_only",
        rows=n,groups=16,synthetic_outputs=n*len(CASES),native_compiled=bool(include),cases=samples)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--native-include");a=p.parse_args()
    print(json.dumps(run(a.native_include),indent=2,sort_keys=True))
