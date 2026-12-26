"""Validate declared matched-budget three-arm evaluation manifests.
Manifest validation cannot establish the truth of a training receipt.
"""
from pathlib import Path
import argparse,hashlib,json,re
from build import ROOT,SPLITS
from score import load_split,predictions,compare
HEX=re.compile(r"^[0-9a-f]{64}$")
ARMS=("before","specialized","general")
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def evaluate(manifest,base_dir,rows,datafile):
    if set(manifest["arms"])!=set(ARMS):raise ValueError("three exact arms required")
    a=manifest["arms"];parent=a["before"]["checkpoint"]
    env=manifest["eval"]
    if env["split"] not in SPLITS or any(r["split"]!=env["split"] for r in rows):raise ValueError("split mismatch")
    if digest(datafile)!=env["dataset_sha256"]:raise ValueError("dataset hash mismatch")
    for k in ("tokenizer_sha256","prompt_wrapper_sha256","decoding_config_sha256"):
        if not isinstance(env[k],str) or not HEX.fullmatch(env[k]):raise ValueError("missing evaluation digest")
    for k in ("max_input_tokens","max_new_tokens"):
        if type(env[k]) is not int or env[k]<=0:raise ValueError("invalid evaluation token budget")
    # The same tokenizer, wrapper, decoder and max output budget must be
    # declared for every arm. Hashes identify external files/settings.
    for k in ARMS:
        run=a[k]
        if not isinstance(run["checkpoint"],str) or not run["checkpoint"].strip():raise ValueError("checkpoint")
        if run["eval"]!=env:raise ValueError("unequal evaluation settings")
        for field in ("input_truncated","output_truncated"):
            if type(run[field]) is not int or run[field]!=0:raise ValueError("truncation invalidates this control")
        if not isinstance(run["receipt"],str) or not run["receipt"].strip():raise ValueError("missing receipt reference")
    if len({a[k]["checkpoint"] for k in ARMS})!=3:raise ValueError("checkpoints must differ")
    if any(a[k]["parent_checkpoint"]!=parent for k in ARMS[1:]):raise ValueError("not same starting checkpoint")
    for k in ("training_tokens","optimizer_updates"):
        if type(a["before"][k]) is not int or a["before"][k]!=0:raise ValueError("before budget must be zero extra")
        v=a["specialized"][k]
        if type(v) is not int or v<=0 or type(a["general"][k]) is not int or a["general"][k]!=v:raise ValueError("unequal/nonpositive training budget")
    for k in ARMS[1:]:
        for field in ("training_config_sha256","training_data_sha256"):
            if not isinstance(a[k][field],str) or not HEX.fullmatch(a[k][field]):raise ValueError("training digest")
        if type(a[k]["seed"]) is not int:raise ValueError("seed missing")
    if a["specialized"]["training_config_sha256"]!=a["general"]["training_config_sha256"] or a["specialized"]["seed"]!=a["general"]["seed"]:raise ValueError("unequal training hyperparameters or seed")
    if a["specialized"]["training_data_sha256"]==a["general"]["training_data_sha256"]:raise ValueError("training datasets must differ")
    p={}
    for k in ARMS:
        path=Path(base_dir)/a[k]["predictions"]
        if digest(path)!=a[k]["predictions_sha256"]:raise ValueError("prediction hash mismatch")
        p[k]=predictions(path)
    return dict(eval=env,checkpoint_ids={k:a[k]["checkpoint"] for k in ARMS},declared_receipts={k:a[k]["receipt"] for k in ARMS},
        training_tokens=a["general"]["training_tokens"],optimizer_updates=a["general"]["optimizer_updates"],
        specialized_vs_before=compare(rows,p["before"],p["specialized"]),
        general_vs_before=compare(rows,p["before"],p["general"]),
        specialized_vs_general=compare(rows,p["general"],p["specialized"]),
        caveat="Declared hashes and equal budgets checked; verify receipt provenance externally. No automatic promotion or retention pass.")
def main():
    p=argparse.ArgumentParser();p.add_argument("manifest",type=Path);arg=p.parse_args()
    m=json.loads(arg.manifest.read_text());s=m["eval"]["split"]
    if s not in SPLITS:raise ValueError("invalid split")
    print(json.dumps(evaluate(m,arg.manifest.parent,load_split(s),ROOT/f"{s}.jsonl.gz"),indent=2,sort_keys=True))
if __name__=="__main__":main()
