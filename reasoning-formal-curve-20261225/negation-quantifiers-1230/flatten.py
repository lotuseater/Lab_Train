import argparse,json
from pathlib import Path
from verify import lines
def flatten(data,split):
 for f in sorted(data.glob("train-*.jsonl" if split=="train" else "held-input-*.jsonl")):
  for r in lines(f):
   for v in r["variants"]:
    for i,q in enumerate(r["queries"]):
     question=q["question"] if split=="train" else q
     item=dict(id=v["ids"][i],prompt=v["prefix"]+question+"\nAnswer:")
     if split=="train":item["answer"]=v["answers"][i]
     yield item
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("split",choices=("train","held"));a=p.parse_args()
 for row in flatten(a.data,a.split):print(json.dumps(row,ensure_ascii=False))
