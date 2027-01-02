"""Exact/prompt+answer 13-token overlap screen against the five existing replay exclusion fixtures."""
import argparse, collections, gzip, hashlib, json, re, unicodedata
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("fixtures",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
PINS={
"eval_check_v1.jsonl":"a4708897a05d45bcf2af07cae6db34dd66d2597f1d0d741b68facd1ccf8b0cb6",
"eval_check_v2.jsonl":"e29c9687c7adca26b8ec055c4bca986bb821e7effc5ccf4979e204c83670cfa0",
"eval_confirm_v1.jsonl":"c4ccba4f3a5b7cd4f2612b16a8b36043a82c6c22bb4be135298021d8139e6598",
"eval_panel_v1.jsonl":"b7e23b00be8b31585675f39e9dcc2d9005fb6463c85b46aa219fa073afd47360",
"general_text_lab_train.jsonl":"1b47fc43403ecbb5f1d632b3f3efbf1ded282dd1b1ce32bedb3042801a5c1291"}
def words(s):return tuple(re.findall(r"\w+",unicodedata.normalize("NFKC",s).casefold(),flags=re.UNICODE))
def windows(w):return {w[i:i+13] for i in range(len(w)-12)}
idx=collections.defaultdict(set);prompts=collections.defaultdict(set);full=collections.defaultdict(set);counts={}
for name,sha in PINS.items():
    raw=(a.fixtures/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha
    rows=[json.loads(s) for s in raw.splitlines() if s.strip()]
    counts[name]=len(rows)
    for i,row in enumerate(rows):
        f=(name,i);q=words(row["prompt"]);t=words(row["text"])
        prompts[q].add(f);full[t].add(f)
        for n in windows(q)|windows(t):idx[n].add(f)
result={}
for split in ("train","dev"):
    b=(a.data/(split+".jsonl.gz")).read_bytes()
    rows=[json.loads(l) for l in gzip.decompress(b).splitlines()]
    exact=collections.Counter();mx=0;hi=0;any_overlap=0
    for r in rows:
        q=words(r["prompt"]);t=words(r["prompt"]+" "+r["response"])
        exact["prompt"]+=bool(prompts.get(q));exact["full"]+=bool(full.get(t))
        by=collections.Counter(f for w in windows(q)|windows(t) for f in idx.get(w,()))
        best=max(by.values(),default=0);mx=max(mx,best);hi+=best>=10;any_overlap+=best>0
    result[split]={"rows":len(rows),"compressed_sha256":hashlib.sha256(b).hexdigest(),"exact_prompt_matches":exact["prompt"],"exact_full_matches":exact["full"],"max_shared_13_word_runs":mx,"rows_with_any_shared_run":any_overlap,"rows_at_10_or_more":hi}
assert all(not r["exact_prompt_matches"] and not r["exact_full_matches"] and not r["rows_at_10_or_more"] for r in result.values()),result
report={"fixture_pins":PINS,"fixture_counts":counts,"threshold":">=10 distinct shared 13-word runs in normalized prompt or full prompt+answer vs a fixture's prompt or text; no template removal","results":result}
a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,indent=2))
