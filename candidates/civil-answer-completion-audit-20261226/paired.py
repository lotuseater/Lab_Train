"""Versioned paired receipt audit; frozen #195 scorer is not changed."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import re

from audit import DECODER, PANELS, Panel, ROOT, read_predictions, verify_sources

IDENTITY = ("panel", "split", "dataset_sha256", "tokenizer_sha256",
            "prompt_format_sha256", "runner_revision", "decode_config_sha256",
            "max_new_tokens", "decode_seed", "evidence_kind")
ARM = ("arm", "checkpoint_manifest_sha256", "raw_sha256")
HASH_FIELDS = ("dataset_sha256", "tokenizer_sha256", "prompt_format_sha256",
               "decode_config_sha256", "checkpoint_manifest_sha256", "raw_sha256")
ALPHAS = (0.05, 0.005)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_pair_sources():
    verify_sources()
    for line in (ROOT/"PAIR-SOURCES.tsv").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        name, expected = line.split("\t")
        b = (ROOT.parent.parent/name).read_bytes()
        actual = hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
        if actual != expected:
            raise ValueError(f"frozen pair source mismatch: {name}")


def manifest(path, raw_path, panel, split):
    m = DECODER.decode(Path(path).read_text(encoding="utf-8").strip())
    if not isinstance(m, dict) or set(m) != set(IDENTITY+ARM):
        raise ValueError("manifest fields mismatch")
    for key in HASH_FIELDS:
        if not isinstance(m[key], str) or not re.fullmatch("[0-9a-f]{64}", m[key]):
            raise ValueError(f"invalid digest: {key}")
    for key in ("arm","runner_revision"):
        if not isinstance(m[key],str) or not m[key].strip():
            raise ValueError(f"invalid identity: {key}")
    if m["panel"] != panel or m["split"] != split:
        raise ValueError("panel/split mismatch")
    if type(m["max_new_tokens"]) is not int or m["max_new_tokens"]<=0:
        raise ValueError("invalid max_new_tokens")
    if type(m["decode_seed"]) is not int or m["decode_seed"]<0:
        raise ValueError("invalid decode_seed")
    if m["evidence_kind"] not in ("synthetic","runner_reported"):
        raise ValueError("invalid evidence_kind")
    if m["dataset_sha256"] != digest(ROOT.parent/PANELS[panel]/f"{split}.jsonl.gz"):
        raise ValueError("dataset digest mismatch")
    if m["raw_sha256"] != digest(raw_path):
        raise ValueError("raw prediction digest mismatch")
    return m


def check_pair(a,b):
    mismatches = [k for k in IDENTITY if a[k]!=b[k]]
    if mismatches:
        raise ValueError("unmatched receipt: "+", ".join(mismatches))
    if a["arm"]==b["arm"]:
        raise ValueError("arm labels must be distinct")


def transition(before,after):
    if len(before)!=len(after) or not before:
        raise ValueError("nonempty matched sequence required")
    if any(type(v) is not bool for v in (*before,*after)):
        raise ValueError("boolean metric required")
    return dict(both_correct=sum(a and b for a,b in zip(before,after)),
                both_incorrect=sum(not a and not b for a,b in zip(before,after)),
                improved=sum(not a and b for a,b in zip(before,after)),
                regressed=sum(a and not b for a,b in zip(before,after)),
                before=sum(before),after=sum(after),total=len(before))


def upper_binomial(k,n,alpha):
    """One-sided CP upper endpoint for IID Bernoulli groups, not for row counts."""
    if type(k) is not int or type(n) is not int or not 0<=k<=n or n<=0 or not 0<alpha<1:
        raise ValueError("invalid binomial inputs")
    if k==n:
        return 1.0
    if k==0:
        return -math.expm1(math.log(alpha)/n)
    def cdf(p):
        return math.fsum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k+1))
    lo,hi=0.0,1.0
    for _ in range(64):
        p=(lo+hi)/2.0
        if cdf(p)>alpha:
            lo=p
        else:
            hi=p
    return hi


def group_report(rows,a,b,key):
    """Groups are authored stories/graphs, not translations, worlds or queries."""
    grouped=defaultdict(list)
    for r in rows:
        grouped[r.get("group_id",r.get("group"))].append(r["id"])
    all_a=[];all_b=[];any_loss=any_gain=mixed=0
    deltas={}
    for g,ids in sorted(grouped.items()):
        x=[a[i][key] for i in ids];y=[b[i][key] for i in ids]
        t=transition(x,y)
        loss=t["regressed"]>0; gain=t["improved"]>0
        any_loss+=loss;any_gain+=gain;mixed+=loss and gain
        all_a.append(all(x));all_b.append(all(y))
        deltas[g]=(t["after"]-t["before"])/t["total"]
    n=len(grouped)
    return dict(groups=n,any_regression=any_loss,any_improvement=any_gain,
                both_gain_and_regression=mixed,
                all_rows_correct_transition=transition(all_a,all_b),
                group_macro_delta=math.fsum(deltas.values())/n, group_deltas=deltas,
                conditional_iid_any_regression_upper={
                    str(alpha):upper_binomial(any_loss,n,alpha) for alpha in ALPHAS})


def compare(rows,a,b,keys):
    ids=[r["id"] for r in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=set(a) or set(ids)!=set(b):
        raise ValueError("paired IDs must match exactly")
    by_language=defaultdict(list)
    for r in rows:
        by_language[r["language"]].append(r["id"])
    out={}
    for key in keys:
        def metric(sub):
            return transition([a[i][key] for i in sub],[b[i][key] for i in sub])
        out[key]=dict(rows=metric(ids),by_language={l:metric(s) for l,s in sorted(by_language.items())},
                      authored_groups=group_report(rows,a,b,key))
    reason=defaultdict(int);content=defaultdict(int);tail=defaultdict(int)
    for i in ids:
        for target,field in ((reason,"finish_reason"),(content,"content"),(tail,"tail")):
            target[a[i][field]+" -> "+b[i][field]]+=1
    return dict(metrics=out,reason_transitions=dict(reason),content_transitions=dict(content),
                tail_transitions=dict(tail), caveat="Conditional IID bounds are design sensitivity only; authored groups are not a probability sample. No promotion/non-forgetting verdict.")


def compare_files(panel,split,before,before_meta,after,after_meta):
    verify_pair_sources()
    ma=manifest(before_meta,before,panel,split)
    mb=manifest(after_meta,after,panel,split)
    check_pair(ma,mb)
    p=Panel(panel);rows=p.rows([split])
    def evaluated(path):
        inputs=read_predictions(path,rows)
        return {r["id"]:p.judge(r,inputs[r["id"]]["output"],inputs[r["id"]]["finish_reason"])
                for r in rows}
    a,b=evaluated(before),evaluated(after)
    keys=("first_correct","clean_stop","first_correct_and_clean","whole_correct_and_clean")
    keys+=("strict_whole","v1_whole","v2_whole") if panel=="retention" else ("schema_valid_whole","structured_whole")
    return dict(panel=panel,split=split,rows=len(rows),before=ma,after=mb,
                **compare(rows,a,b,keys))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--panel",choices=PANELS,required=True)
    p.add_argument("--split",choices=("dev","test"),required=True)
    for field in ("before","before-meta","after","after-meta"):
        p.add_argument("--"+field,required=True)
    a=p.parse_args()
    print(json.dumps(compare_files(a.panel,a.split,a.before,a.before_meta,a.after,a.after_meta),
                     indent=2,sort_keys=True))


if __name__=="__main__":
    main()
