"""Predeclared synthetic comparisons, fixture verification and native grader check."""
import argparse,json
from pathlib import Path
from bridge import (Panel, analyze, verify_sources, verify_lab_fixture, lab_arms,
                    check_blob,pins,ROOT,read_json)

def alternate(r):
    a=r["answer"]
    flips={"yes":"no","no":"yes","unknown":"yes","так":"ні","ні":"так","невідомо":"так"}
    return flips[a] if a in flips else str(int(a)+1)

def outputs(rows,kind,arm,reason=None):
    out={}
    for r in rows:
        g=r["answer"];raw=g;stop="eos"
        if arm=="after":
            if kind=="repeat":raw=g+" "+g
            if kind=="conflict":raw=g+"\n"+alternate(r)
            if kind=="wrong":raw=alternate(r)
            if kind=="unparsed_tail":raw=g+" @@"
            if kind=="finish_only":stop="length"
        if reason is not None:stop=reason
        out[r["id"]]=dict(id=r["id"],output=raw,finish_reason=stop)
    return out

def compact(x):
    return dict(metrics={k:v["rows"] for k,v in x["metrics"].items()},
                whole_pairs={k:v["pairs"] for k,v in x["whole_contrasts"].items()},
                first_pairs={k:v["pairs"] for k,v in x["first_contrasts"].items()},
                stop_metadata_known=x["stop_metadata_known"],stop_metrics_omitted=x["stop_metrics_omitted"],
                native_vs_whole=x["native_vs_whole"],tail_transitions=x["tail_transitions"])

def run(name):
    verify_sources();p=Panel(name);out={}
    for split in ("dev","test"):
        rows=p.rows(split);n=len(rows);cases={}
        for kind in ("repeat","conflict","wrong","unparsed_tail","finish_only"):
            a,b=outputs(rows,kind,"before"),outputs(rows,kind,"after")
            x=analyze(p,split,a,b);m=x["metrics"]
            whole=n if kind=="finish_only" else 0
            first=0 if kind=="wrong" else n
            assert m["whole_correct"]["rows"]["before"]==n and m["whole_correct"]["rows"]["after"]==whole
            assert m["first_correct"]["rows"]["after"]==first
            assert m["clean_stop"]["rows"]["after"]==(0 if kind=="finish_only" else n)
            # Cross-check whole score against the original panel function, not a second replacement.
            for arm,col in ((a,"before"),(b,"after")):
                expected=p.score.score(rows,{k:v["output"] for k,v in arm.items()})["overall"]["correct"]
                assert m["whole_correct"]["rows"][col]==expected
            for q in x["whole_contrasts"].values():
                assert q["pairs"]["regressed"]==(0 if kind=="finish_only" else q["pairs"]["total"])
            cases[kind]=compact(x)
        out[split]=dict(rows=n,groups=len({r["group_id"] for r in rows}),synthetic_outputs=10*n,cases=cases)
    return dict(panel=name,splits=out)

def run_native(path):
    verify_sources();p=Panel("quant");rows=p.rows("dev");n=len(rows);d=Path(path)
    fixture=verify_lab_fixture(d/"dev.jsonl",d/"fixture.jsonl",d/"key.jsonl",d/"fixture.manifest.json",p)
    check_blob(d/"partial-fixture.json",pins(ROOT/"LAB-SOURCES.tsv")["tools/lab-native/tests/eval_panel/result_civil_worlds.json"])
    # This is a six-row unit-test fixture, not a genuine or complete model receipt.
    try:lab_arms(read_json(d/"partial-fixture.json"),rows)
    except ValueError as e:
        assert "incomplete or foreign receipt" in str(e)
    else:raise AssertionError("incomplete fixture accepted")
    a,b=outputs(rows,"conflict","before","unknown"),outputs(rows,"conflict","after","unknown")
    native_receipt={"compare":{"text":{"samples":[dict(id=r["id"],prompt=r["prompt"],reference_answer="\n"+r["answer"],
        original=a[r["id"]]["output"],trained=b[r["id"]]["output"]) for r in rows]}}}
    aa,bb=lab_arms(native_receipt,rows)
    assert aa==a and bb==b
    x=analyze(p,"dev",aa,bb,d)
    assert x["metrics"]["whole_correct"]["rows"]["after"]==0
    assert x["metrics"]["native_correct"]["rows"]["before"]==n
    assert x["metrics"]["native_correct"]["rows"]["after"]==n
    assert x["metrics"]["first_correct"]["rows"]["after"]==n
    assert x["native_vs_whole"]["after"]["native_only"]==n
    assert x["stop_metadata_known"]=={"before":0,"after":0,"total_per_arm":n}
    assert x["stop_metrics_omitted"] and "clean_stop" not in x["metrics"]
    return dict(fixture=fixture,incomplete_fixture_rejected=True,synthetic_outputs=2*n,comparison=compact(x))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("panel",choices=("quant","rules","native"));p.add_argument("--lab-dir")
    a=p.parse_args()
    print(json.dumps(run_native(a.lab_dir) if a.panel=="native" else run(a.panel),sort_keys=True,indent=2))
