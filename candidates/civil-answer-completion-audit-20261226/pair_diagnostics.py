"""Compact deterministic receipt of the independently asserted controls."""
import json
from pathlib import Path
import subprocess
import sys

from paired import ALPHAS, upper_binomial

ROOT=Path(__file__).resolve().parent

def run():
    result={}
    for panel in ("retention","anchor"):
        for split in ("dev","test"):
            data=json.loads(subprocess.check_output([sys.executable,"pair_controls.py",panel,split],cwd=ROOT))
            cases=data.pop("cases")
            data["case_metrics"]={}
            for key,c in cases.items():
                data["case_metrics"][key]={}
                for metric,v in c["metrics"].items():
                    g=v["authored_groups"]
                    t=v["rows"]; z=g["all_rows_correct_transition"]
                    data["case_metrics"][key][metric]=[
                        t["before"],t["after"],t["improved"],t["regressed"],
                        g["any_improvement"],g["any_regression"],g["both_gain_and_regression"],
                        z["before"],z["after"]]
            result[f"{panel}:{split}"]=data
    return dict(panels=result, independent_groups_needed_zero_loss_5pct={
        str(a):next(n for n in range(1,1000) if upper_binomial(0,n,a)<=0.05) for a in ALPHAS},
        metric_columns=["before_rows","after_rows","improved_rows","regressed_rows",
                        "groups_any_improvement","groups_any_regression","groups_mixed",
                        "before_all_correct_groups","after_all_correct_groups"],
        note="Synthetic comparisons only. IID design sensitivity; authored groups are not a probability sample.")

if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
