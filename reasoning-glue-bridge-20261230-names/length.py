"""Hold document content fixed and extend the support of name lengths."""
from pathlib import Path
import gzip
import json
import sys
from prepare import source, renamed, encode, check, HERE

train_names = {"wide": ["Sue", "Ulla", "Ivona", "Roland"],
               "wide2": ["Sue", "Ulla", "Ingrid", "Robin"]}
held = {7: "Abigail Cameron Deborah Gabriel Jasmine Leonard Natalie Vincent".split(),
        8: "Beatrice Caroline Danielle Franklin Harrison Isabella Jonathan Margaret".split()}

def build(root, write=False):
    dev = source("dev")
    logic = [r for r in dev if r["subject"]=="logic"]
    extra = []
    for length,names in held.items():
        for row,name in zip(logic,names,strict=True):
            assert len(name)==length
            extra.append(renamed(row,"Jill",name,str(length)))
    check("beyond.jsonl", extra, write)
    long = list(map(json.loads,(HERE/"long.jsonl").read_text().splitlines()))+extra
    words = list(map(json.loads,(HERE/"words.jsonl").read_text().splitlines()))
    for arm,names in dict(mixed=["Sue","Ulla","Ivo","Rory"],**train_names).items():
        rows = [renamed(r,"Sue",names[(i//9)%4],arm) for i,r in enumerate(source("train"))]
        check(arm+".jsonl",[r for r in rows if r["subject"]=="logic"],write and arm!="mixed")
        for name in names:
            assert sorted(r["answer"] for r in rows if name in r["prompt"])==sorted(["true","false","unknown"]*2)
        for r in long:
            name=r["prompt"].split(". ")[1].split()[0]
            assert all(name not in x["prompt"].split() for x in rows)
        for field in ("id","prompt"):
            assert len({r[field] for r in rows+dev+words+long})==152
        out=root/arm
        out.mkdir(parents=True,exist_ok=True)
        for split,items in [("train",rows),("dev",dev),("words",words),("long",long)]:
            (out/(split+".jsonl.gz")).write_bytes(gzip.compress(encode(items),mtime=0))

if __name__=="__main__":
    build(Path(sys.argv[1]),"--write" in sys.argv)
