"""One separate exact/13-word lexical screen against the frozen 48-question panel."""
import json, hashlib, re, unicodedata, sys
from pathlib import Path
def rows(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines()]
def words(s):
    return re.findall(r"\w+", unicodedata.normalize("NFKC",s).casefold(),flags=re.UNICODE)
def windows(w,n=13):return set(tuple(w[i:i+n]) for i in range(len(w)-n+1))
if len(sys.argv)!=3:raise SystemExit("verify_overlap.py generated_dir frozen_panel")
root,panel=map(Path,sys.argv[1:])
sha=hashlib.sha256(panel.read_bytes()).hexdigest()
assert sha in {"997f084b9aa99d0b7a0361376efade181227d61fd3e47af32af9d64800d513b2","0fd23cd443ccba03e338273c1190ed98e67f3250689c03b4fda00950b3f54c32"}
questions=rows(panel)
assert len(questions)==48
norm=[words(x["prompt"]) for x in questions]
held=[windows(x) for x in norm]
maximum=0
for split in ("train","dev"):
    for row in rows(root/(split+".jsonl")):
        w=words(row["prompt"])
        assert w not in norm
        for h in held:maximum=max(maximum,len(windows(w)&h))
assert maximum==0, maximum
print("960 prompts: zero exact normalized matches, zero shared 13-word runs against 48 frozen questions")
