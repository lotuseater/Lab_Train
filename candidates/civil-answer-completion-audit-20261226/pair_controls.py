"""Synthetic paired controls against actual frozen panel IDs, not model outputs."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
import tempfile

from audit import Panel, PANELS, ROOT
from paired import compare_files, digest, upper_binomial, verify_pair_sources


def write_receipt(directory,name,outputs,panel,split,**overrides):
    path=directory/(name+".jsonl")
    meta=directory/(name+".json")
    with path.open("w",encoding="utf-8") as f:
        for i,raw,reason in outputs:
            f.write(json.dumps({"id":i,"output":raw,"finish_reason":reason},ensure_ascii=False)+"\n")
    m=dict(panel=panel,split=split,dataset_sha256=digest(ROOT.parent/PANELS[panel]/f"{split}.jsonl.gz"),
           tokenizer_sha256="1"*64,prompt_format_sha256="2"*64,runner_revision="synthetic-control-v1",
           decode_config_sha256="3"*64,max_new_tokens=128,decode_seed=0,
           evidence_kind="synthetic",arm=name,checkpoint_manifest_sha256="4"*64,
           raw_sha256=digest(path))
    m.update(overrides)
    meta.write_text(json.dumps(m,sort_keys=True)+"\n",encoding="utf-8")
    return path,meta


def run(panel,split):
    verify_pair_sources()
    p=Panel(panel)
    rows=p.rows([split]);wrong=p.wrong_texts(rows)
    buckets=defaultdict(list)
    for r in rows:
        buckets[r.get("group_id",r.get("group"))].append(r)
    n=len(rows);g=len(buckets)
    gold={r["id"]:p.gold_text(r) for r in rows}
    first={s[0]["id"] for s in buckets.values()}
    second={s[1]["id"] for s in buckets.values()}
    whole="v2_whole" if panel=="retention" else "structured_whole"
    def generate(kind,arm):
        ans=[]
        for r in rows:
            i=r["id"];raw=gold[i];reason="eos"
            if kind=="balanced_swaps" and (i in first if arm=="before" else i in second):
                raw=wrong[i]
            elif kind=="finish_only" and i in first and arm=="before":
                reason="length"
            elif kind=="repeat_repair" and i in first and arm=="before":
                raw=raw+" "+raw;reason="length"
            elif kind=="misleading_aggregate" and arm=="before" and i in first|second:
                raw=wrong[i]
            elif kind=="misleading_aggregate" and arm=="after" and any(i==s[2]["id"] for s in buckets.values()):
                raw=wrong[i]
            ans.append((i,raw,reason))
        return ans
    cases={}
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for kind in ("zero_discordance","balanced_swaps","finish_only","repeat_repair","misleading_aggregate"):
            a,ma=write_receipt(d,"before",generate(kind,"before"),panel,split)
            b,mb=write_receipt(d,"after",generate(kind,"after"),panel,split)
            r=compare_files(panel,split,a,ma,b,mb)
            metrics=r["metrics"]
            w=metrics[whole];f=metrics["first_correct"];c=metrics["clean_stop"];j=metrics["whole_correct_and_clean"]
            def moves(m):return (m["rows"]["improved"],m["rows"]["regressed"],m["authored_groups"]["any_regression"],m["authored_groups"]["both_gain_and_regression"])
            exp={
                "zero_discordance":((0,0,0,0),)*4,
                "balanced_swaps":((g,g,g,g),(g,g,g,g),(0,0,0,0),(g,g,g,g)),
                "finish_only":((0,0,0,0),(0,0,0,0),(g,0,0,0),(g,0,0,0)),
                "repeat_repair":((g,0,0,0),(0,0,0,0),(g,0,0,0),(g,0,0,0)),
                "misleading_aggregate":((2*g,g,g,g),(2*g,g,g,g),(0,0,0,0),(2*g,g,g,g))}
            assert tuple(map(moves,(w,f,c,j)))==exp[kind],(kind,moves(w),exp[kind])
            if kind in ("balanced_swaps","misleading_aggregate"):
                assert w["authored_groups"]["all_rows_correct_transition"]["both_incorrect"]==g
            # Preserve detailed metrics but not synthetic identities/temporary receipts.
            cases[kind]={k:r[k] for k in ("metrics","reason_transitions","content_transitions","tail_transitions")}
    return dict(panel=panel,split=split,source_rows=n,authored_groups=g,
                temporary_pairs=5*n,synthetic_outputs=10*n,
                zero_any_regression_upper={str(a):upper_binomial(0,g,a) for a in (0.05,0.005)},
                incorrectly_row_iid_upper={str(a):upper_binomial(0,n,a) for a in (0.05,0.005)},
                cases=cases)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("panel",choices=PANELS);p.add_argument("split",choices=("dev","test"))
    a=p.parse_args();print(json.dumps(run(a.panel,a.split),indent=2,sort_keys=True))
