"""Synthetic predeclared trajectories on frozen quantitative dev; no model outputs."""
import argparse,json,tempfile,shutil
from pathlib import Path
from collections import defaultdict
from stage_chain import ROOT,STAGES,QUEUE,bridge,report,verify_queue,verify_sources

def wrong(r):
    return {"yes":"no","no":"yes","так":"ні","ні":"так"}[r["answer"]] if r["operation"]=="boundary" else str(int(r["answer"])+1)

def receipts(kind):
    panel=bridge.Panel("quant");rows=panel.rows("dev");groups=defaultdict(list)
    for r in rows:groups[r["group_id"]].append(r["id"])
    focal=[{v[i] for v in groups.values()} for i in range(3)]
    out={}
    for j,s in enumerate(STAGES):
        samples=[]
        for r in rows:
            i=r["id"];g=r["answer"];orig=g;trained=g
            if kind=="moving_loss" and i in focal[j]:trained=wrong(r)
            elif kind=="return_loss" and i in focal[(0,1,0)[j]]:trained=wrong(r)
            elif kind=="format_repair" and s=="child" and i in focal[0]:trained=g+"\n"+wrong(r)
            elif kind=="original_drift" and s=="child" and i in focal[0]:orig=g+"\n"
            samples.append(dict(id=i,prompt=r["prompt"],reference_answer="\n"+g,original=orig,trained=trained))
        out[s]={"compare":{"text":{"samples":samples}},"synthetic_stage":s}
    return out

def condensed(q):
    def slim_pair(v):
        return dict(metrics={k:x["rows"] for k,x in v["metrics"].items()},
                    whole_pairs={k:x["pairs"] for k,x in v["whole_pairs"].items()})
    out={k:q[k] for k in ("rows","groups","received_stages","missing_stages","original_exact","common_original_raw_exact","stop_metadata_known","stop_metrics_omitted","native_reader_revision")}
    out["within_receipt"]={k:slim_pair(v) for k,v in q["within_receipt"].items()}
    out["original_drift"]={k:slim_pair(v) for k,v in q["original_drift"].items()}
    if q["chain"] is None:
        out["chain"]=None;out["chain_blocker"]=q["chain_blocker"]
    else:
        c=q["chain"];c2={}
        def short(t):return {k:v for k,v in t.items() if k!="by_stratum"}
        c2.update(columns=c["columns"],trained_pairwise={k:slim_pair(v) for k,v in c["trained_pairwise"].items()},
                  trajectories={k:short(v) for k,v in c["trajectories"].items()},
                  whole_pair_trajectories={k:short(v) for k,v in c["whole_pair_trajectories"].items()},
                  first_pair_trajectories={k:short(v) for k,v in c["first_pair_trajectories"].items()})
        out["chain"]=c2
    return out

def run(queue_dir,native_include=None):
    verify_sources();q=verify_queue(queue_dir);cases={}
    with tempfile.TemporaryDirectory() as d:
        for id in QUEUE.values():shutil.copyfile(Path(queue_dir)/(id+".req"),Path(d)/(id+".req"))
        bad=Path(d)/(QUEUE["child"]+".req")
        bad.write_bytes(bad.read_bytes()+b"\n")
        try:verify_queue(d)
        except ValueError:pass
        else:raise AssertionError("changed queue request accepted")
    for kind in ("moving_loss","return_loss","format_repair","original_drift"):
        # Native C++ control only on format_repair, using real pinned grader.
        x=report(receipts(kind),native_include=native_include if kind=="format_repair" else None)
        if kind=="original_drift":
            assert not x["common_original_raw_exact"] and x["chain"] is None
            assert x["original_exact"]["child"]["exact_rows"]==80
            assert x["original_exact"]["child"]["all_exact_groups"]==0
            assert x["original_drift"]["child"]["metrics"]["whole_correct"]["rows"]["regressed"]==0
        else:
            assert x["common_original_raw_exact"] and x["chain"] is not None
            c=x["chain"];w=c["trajectories"]["whole_correct"]
            if kind=="moving_loss":
                assert w["patterns"]=={"1011":16,"1101":16,"1110":16,"1111":48}
                assert w["rows_loss_then_gain"]==32 and w["rows_gain_then_loss"]==0
                for k in ("parent_to_child","child_to_long","parent_to_long"):
                    t=c["trained_pairwise"][k]["metrics"]["whole_correct"]["rows"]
                    assert (t["before"],t["after"],t["improved"],t["regressed"])==(80,80,16,16)
                assert w["groups_any_adjacent_loss"]==16
                assert c["whole_pair_trajectories"]["base_changed"]["patterns"]=={"1001":16,"1111":16}
            elif kind=="return_loss":
                assert w["patterns"]=={"1010":16,"1101":16,"1111":64}
                assert w["rows_gain_then_loss"]==16 and w["rows_loss_then_gain"]==32
                assert c["trained_pairwise"]["parent_to_long"]["metrics"]["whole_correct"]["rows"]["regressed"]==0
            else:
                assert w["patterns"]=={"1101":16,"1111":80}
                assert c["trajectories"]["first_correct"]["patterns"]=={"1111":96}
                if native_include is not None:
                    assert c["trajectories"]["native_correct"]["patterns"]=={"1111":96}
        cases[kind]=condensed(x)
    # Prefix is useful when the long child is still pending or failed.
    r=receipts("moving_loss")
    x=report({s:r[s] for s in ("parent","child")})
    assert x["chain"]["columns"]==["original","parent","child"] and x["missing_stages"]==["long"]
    cases["prefix"]=condensed(x)
    y=report({"parent":r["parent"]})
    assert y["chain"] is None and y["missing_stages"]==["child","long"]
    cases["single"]=condensed(y)
    return dict(queue=q,modified_queue_rejected=True,cases=cases,synthetic_receipt_observations=(4*3+2+1)*2*96,
                note="All result receipts in controls are synthetic; queue requests are actual pinned bytes. No model result.")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--queue-dir",required=True);p.add_argument("--native-include");p.add_argument("--compact",action="store_true")
    a=p.parse_args();print(json.dumps(run(a.queue_dir,a.native_include),sort_keys=True,indent=None if a.compact else 2,separators=(",",":") if a.compact else None))
