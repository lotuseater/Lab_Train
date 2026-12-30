"""Convert compact grouped data to one model prompt per row, no audit-key leakage."""
import argparse,json
from pathlib import Path
from verify import lines

def flatten(data,split):
    pattern="train-*.jsonl" if split=="train" else "held-input-*.jsonl"
    for path in sorted(data.glob(pattern)):
        for r in lines(path):
            for q in r["queries"]:
                row={"id":q["id"],"prompt":r["prefix"]+q["question"]+"\nAnswer:"}
                if split=="train":row["answer"]=q["answer"]
                yield row

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("split",choices=("train","held"));a=p.parse_args()
    for r in flatten(a.data,a.split):print(json.dumps(r,ensure_ascii=False))
