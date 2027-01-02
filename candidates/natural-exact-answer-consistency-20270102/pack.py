"""Deterministically pack the independently verified JSONL files."""
import argparse, collections, hashlib, json, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("generated",type=Path);p.add_argument("destination",type=Path)
p.add_argument("frozen_panel",type=Path);a=p.parse_args()
root,d=a.generated,a.destination
d.mkdir(parents=True,exist_ok=True)
def sha(z):return hashlib.sha256(z.read_bytes()).hexdigest()
panel=sha(a.frozen_panel)
assert panel in {"997f084b9aa99d0b7a0361376efade181227d61fd3e47af32af9d64800d513b2","0fd23cd443ccba03e338273c1190ed98e67f3250689c03b4fda00950b3f54c32"}
report={"id":"natural-exact-answer-consistency-20270102","created":"2027-01-02","schema":"id, group_id, topic, language, prompt, response","source":"newly authored by this study","seed":202701020615,"split":{"train_worlds":384,"dev_worlds":96,"languages":["en","uk"],"families":6,"train_rows":768,"dev_rows":192,"dev_wording":"third template per language, absent from train"},"files":{},"screened_panel_sha256":panel,"lexical_overlap":{"exact_normalized":0,"maximum_shared_13_word_runs":0}}
for k in ("train","dev","key"):
    x=root/(k+".jsonl");y=d/(k+".jsonl.gz")
    with y.open("wb") as out:subprocess.run(["gzip","-n","-9","-c",str(x)],stdout=out,check=True)
    report["files"][y.name]={"sha256":sha(y),"uncompressed_sha256":sha(x),"rows":len(x.read_text().splitlines())}
for k in ("train","dev"):
    r=[json.loads(l) for l in (root/(k+".jsonl")).read_text().splitlines()]
    report["split"][k+"_topics"]=dict(collections.Counter(x["topic"] for x in r))
    report["split"][k+"_language"]=dict(collections.Counter(x["language"] for x in r))
    report["split"][k+"_max_prompt_bytes"]=max(len(x["prompt"].encode()) for x in r)
    report["split"][k+"_max_response_bytes"]=max(len(x["response"].encode()) for x in r)
(d/"MANIFEST.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
