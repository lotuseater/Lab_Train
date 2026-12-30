"""Explicit model-facing input; held contains no answers or gold relation metadata."""
import argparse,json
from pathlib import Path
from verify import lines
def flat(data,split):
 for f in sorted(data.glob("train-*.jsonl" if split=="train" else "held-input-*.jsonl")):
  for r in lines(f):
   for q in r["queries"]:
    row=dict(id=q["id"],prompt=r["prefix"]+q["question"]+"\nAnswer:")
    if split=="train":row["answer"]=q["answer"]
    yield row
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("split",choices=("train","held"));a=p.parse_args()
 for row in flat(a.data,a.split): print(json.dumps(row,ensure_ascii=False))
