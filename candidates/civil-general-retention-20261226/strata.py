"""Hand-authored semantic operation labels; lexical presence is separate."""
from pathlib import Path
import re,csv
from build import ROOT,norm
OPERATIONS={"arithmetic","time_calculation","comparison","reference_binding","explicit_retrieval","linguistic_inference"}
MODES={"explicit","derived"}
def annotations():
    out={}
    with (ROOT/"operations.tsv").open() as f:
        for r in csv.DictReader(f,delimiter="\t"):
            g=r["group_id"]
            if g in out or r["operation"] not in OPERATIONS or r["answer_mode"] not in MODES or not r["reason"]:
                raise ValueError("invalid operation annotation")
            if (r["operation"]=="explicit_retrieval")!=(r["answer_mode"]=="explicit"):
                raise ValueError("operation and mode mismatch")
            out[g]=r
    return out
def literal(r):
    context=norm(r["prompt"].split("\n")[0])
    return any(re.search(r"(?<!\w)"+re.escape(norm(a))+r"(?!\w)",context) for a in r["accepted"])
def strata(r, ann):
    a=ann[r["group_id"]];l="literal" if literal(r) else "nonliteral"
    return {"operation":a["operation"],"answer_mode":a["answer_mode"],"literal_presence":l,"mode_x_literal":a["answer_mode"]+"/"+l}
