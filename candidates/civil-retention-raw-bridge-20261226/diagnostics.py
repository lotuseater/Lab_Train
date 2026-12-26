"""Reproduce compact control report, preserving native-vs-strict distinctions."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def run(panel,lab_dir=None):
    cmd=[sys.executable,"bridge_controls.py",panel]
    if lab_dir is not None:cmd+=["--lab-dir",str(lab_dir)]
    return json.loads(subprocess.check_output(cmd,cwd=ROOT))
def compact(q):
    def m(x):return [x["before"],x["after"],x["improved"],x["regressed"],x["total"]]
    return dict(metrics={k:m(v) for k,v in q["metrics"].items()},
                whole_pairs={k:m(v) for k,v in q["whole_pairs"].items()},
                first_pairs={k:m(v) for k,v in q["first_pairs"].items()},
                stop_metadata_known=q["stop_metadata_known"],stop_metrics_omitted=q["stop_metrics_omitted"],
                native_vs_whole=q["native_vs_whole"])
def main(lab_dir):
    out={}
    for panel in ("quant","rules"):
        q=run(panel)
        out[panel]={split:{**{k:v for k,v in s.items() if k!="cases"},
                          "cases":{c:compact(x) for c,x in s["cases"].items()}}
                    for split,s in q["splits"].items()}
    n=run("native",lab_dir)
    out["native"]={**n,"comparison":compact(n["comparison"])}
    out["metric_columns"]=["before","after","improved","regressed","total"]
    out["note"]="All raw outputs are synthetic; native fixture is actual pinned source, no model receipt."
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--lab-dir",required=True);a=p.parse_args()
    print(json.dumps(main(a.lab_dir),indent=2,sort_keys=True))
