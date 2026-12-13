#!/usr/bin/env python3
"""Verify local bytes, counts, bilingual grouping, source IDs and candidate-only status."""
import hashlib, json, pathlib, unicodedata
root=pathlib.Path(__file__).resolve().parent
m=json.loads((root/"manifest.json").read_text())
for name, meta in m["files"].items():
    b=(root/name).read_bytes()
    assert len(b)==meta["bytes"], name
    assert hashlib.sha256(b).hexdigest()==meta["sha256"], name
    assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==meta["git_blob_sha1"], name
rows=[json.loads(line) for p in sorted((root/"train").glob("*.jsonl")) for line in p.read_text().splitlines() if line]
assert len(rows)==m["rows"]
norm=lambda s:" ".join(unicodedata.normalize("NFKC",s).lower().split())
assert len({norm(r["prompt"]) for r in rows})==len(rows)
assert len({r["id"] for r in rows})==len(rows)
groups={}
from collections import Counter
for r in rows:
    assert r["admission"]=="candidate_not_admitted" and r["split"]=="train_candidate"
    assert r["prompt"].strip() and r["answer"].strip()
    groups.setdefault(r["case_id"],[]).append(r)
assert len(groups)==m["authored_case_ids"]
assert all(len(g)==2 and {r["language"] for r in g}=={"en","uk"} and len({r["group_id"] for r in g})==1 for g in groups.values())
for k,c in m["counts"].items():
    assert Counter(r[k] for r in rows)==c
review=[json.loads(l) for l in (root/"prior-factual-review.jsonl").read_text().splitlines() if l]
assert len(review)==43
print(json.dumps({"rows":len(rows),"cases":len(groups),"factual_review_entries":len(review),"status":"candidate_not_admitted","byte_checks":"pass"}))
