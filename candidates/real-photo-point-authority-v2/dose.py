"""Measure compact JSON answer lengths at both resolutions on the deployed tokenizer."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess

from PIL import Image

from acquire import lines
from build import digest
from pack import encode


def measure(root, encoder, tokenizer):
    records=defaultdict(list)
    texts=[]
    classes=[]
    for split in ("train","held"):
        masks={t["target_id"]:t for t in lines(root/split/"masks.jsonl")}
        cache={}
        for k in lines(root/split/"targets.jsonl"):
            target=k["target_id"]
            for grid in (24,48):
                if target is None:
                    answer=k["answer"]
                else:
                    key=target,grid
                    if key not in cache:
                        t=masks[target]
                        mask=Image.open(root/t["mask"])
                        runs,_,_=encode(mask,grid)
                        cache[key]={"status":"outlined","runs":runs}
                    answer=cache[key]
                texts.append({"prompt":json.dumps(answer,separators=(",",":"),sort_keys=True)})
                classes.append(f"{split}/{k['language']}/{grid}/"+answer["status"])
    result=subprocess.run([str(encoder.resolve()),str(tokenizer)],check=True,text=True,capture_output=True,
                          input="".join(json.dumps(r)+"\n" for r in texts))
    for k,encoded in zip(classes,result.stdout.splitlines(),strict=True):
        records[k].append(len(json.loads(encoded)))
    return {"tokenizer_sha256":digest((tokenizer/"tokenizer.json").read_bytes()),
            "tokens_by_split_language_grid_status":{
                k:{"rows":len(v),"tokens":sum(v),"max":max(v),"mean":sum(v)/len(v)}
                for k,v in records.items()}}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("release","native_encoder","tokenizer_directory"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    print(json.dumps(measure(a.release,a.native_encoder,a.tokenizer_directory),indent=2,sort_keys=True))
