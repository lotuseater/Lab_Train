"""Blind human review export and agreement triage; no automatic relabeling."""
import argparse, hashlib, json
from collections import Counter,defaultdict
from pathlib import Path
from build import ROOT,SPLITS,LANGS,norm
from score import load_split
import score_dual as v1
import score_triple as v2

NATURAL={"natural","minor","major"}
SEMANTIC={"unambiguous","ambiguous","invalid"}
FIELDS={"review_id","answer","naturalness","interpretability","note"}

def blinded(rs):
    # Opaque, deterministic IDs; no gold, world, skill, question/group IDs.
    # This is answer blinding, not a secret test or cryptographic access control.
    result={}
    for r in rs:
        key=hashlib.sha256(("civil-review-177-v2|"+r["id"]).encode()).hexdigest()[:24]
        if key in result:raise ValueError("review id collision")
        result[key]=r
    return dict(sorted(result.items()))

def export(rs):
    return [{"review_id":k,"prompt":r["prompt"]} for k,r in blinded(rs).items()]

def validate(rs,review):
    ids=set(blinded(rs))
    if set(review)!=ids:raise ValueError("review must cover exact requested packet")
    for k,p in review.items():
        if not isinstance(p,dict) or set(p)!=FIELDS or p["review_id"]!=k or not isinstance(p["answer"],str) or not p["answer"].strip():
            raise ValueError("invalid review record")
        if (not isinstance(p["naturalness"],str) or p["naturalness"] not in NATURAL or
            not isinstance(p["interpretability"],str) or p["interpretability"] not in SEMANTIC or not isinstance(p["note"],str)):
            raise ValueError("invalid annotation")
        if (p["naturalness"]!="natural" or p["interpretability"]!="unambiguous") and not p["note"].strip():
            raise ValueError("issue needs rationale")

def read(path):
    def strict(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate key")
            out[k]=v
        return out
    out={}
    for line in Path(path).read_text().splitlines():
        if not line.strip():continue
        p=json.loads(line,object_pairs_hook=strict)
        if not isinstance(p,dict) or not isinstance(p.get("review_id"),str) or p["review_id"] in out:
            raise ValueError("malformed or duplicate review")
        out[p["review_id"]]=p
    return out

def triage(rs,a,b):
    validate(rs,a);validate(rs,b)
    old=v1.alias_map();extra=v2.extension_map()
    allcounts=Counter();bygroup=defaultdict(Counter);flagged=[]
    for k,r in blinded(rs).items():
        x,y=a[k],b[k]
        gold=v2.canonical(r,r["answer"],old,extra)
        ax,ay=(v2.canonical(r,z["answer"],old,extra) for z in (x,y))
        # Two unknown strings are NOT an established semantic match.
        known_agree=ax is not None and ay is not None and ax==ay
        text_agree=norm(x["answer"])==norm(y["answer"])
        gold_agree=ax==gold and ay==gold
        fluency=x["naturalness"]==y["naturalness"]=="natural"
        clear=x["interpretability"]==y["interpretability"]=="unambiguous"
        flags=[]
        if not known_agree:flags.append("unresolved_semantic_agreement")
        if not gold_agree:flags.append("gold_disagreement_or_unknown")
        if not fluency:flags.append("naturalness_review")
        if not clear:flags.append("interpretability_review")
        for c in (allcounts,bygroup[r["group_id"]]):
            c["rows"]+=1;c["text_agreement"]+=text_agree;c["known_class_agreement"]+=known_agree
            c["both_align_with_gold_under_v2"]+=gold_agree;c["both_natural"]+=fluency;c["both_unambiguous"]+=clear
            c["flagged"]+=bool(flags)
        if flags:flagged.append({"review_id":k,"group_id":r["group_id"],"prompt":r["prompt"],"reference":r["answer"],
                                 "flags":flags,"review_a":x,"review_b":y})
    return dict(overall=dict(allcounts),by_group={k:dict(v) for k,v in sorted(bygroup.items())},flagged=flagged,
                interpretation="Agreement under finite v2 is triage, not human validity; manually adjudicate flagged and sample unflagged groups. Do not alter frozen data.")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("emit","triage"));p.add_argument("--split",choices=SPLITS,required=True);p.add_argument("--language",choices=LANGS,required=True)
    p.add_argument("--review-a");p.add_argument("--review-b");a=p.parse_args()
    v2.verify_sources();rs=[r for r in load_split(a.split) if r["language"]==a.language]
    if a.mode=="emit":
        if a.review_a or a.review_b:p.error("emit does not read answers")
        for r in export(rs):print(json.dumps(r,ensure_ascii=False))
    else:
        if not a.review_a or not a.review_b:p.error("two independently completed review files are required")
        result=triage(rs,read(a.review_a),read(a.review_b))
        result["dataset_sha256"]=hashlib.sha256((ROOT/f"{a.split}.jsonl.gz").read_bytes()).hexdigest()
        result["language"]=a.language;result["split"]=a.split
        print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=="__main__":main()
