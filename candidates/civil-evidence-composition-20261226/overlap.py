"""Compare prompts with explicit external JSONL/gzip JSONL inputs (no network)."""
import argparse
import gzip
import json
from pathlib import Path
from build_audit import load_groups, materialize, norm, shingles

def main():
    p=argparse.ArgumentParser()
    p.add_argument("inputs", nargs="+", type=Path)
    a=p.parse_args()
    rows=materialize(load_groups())
    new=[(r["id"],norm(r["prompt"]),shingles(r["prompt"])) for r in rows]
    report=[]
    for path in a.inputs:
        opener=gzip.open if path.suffix==".gz" else open
        n=0
        exact=0
        maximum=0.0
        with opener(path,"rt",encoding="utf-8") as f:
            for line in f:
                if not line.strip(): continue
                old=json.loads(line)
                prompt=old.get("prompt", old.get("text"))
                if not isinstance(prompt,str):
                    raise ValueError(f"{path}: unsupported row schema")
                n+=1
                text=norm(prompt)
                gram=shingles(prompt)
                for _,nt,ng in new:
                    exact+=nt==text
                    maximum=max(maximum,len(gram&ng)/max(1,len(gram|ng)))
        report.append(dict(file=path.name,old_rows=n,exact_prompt_pair_matches=exact,max_word5_jaccard=maximum))
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
