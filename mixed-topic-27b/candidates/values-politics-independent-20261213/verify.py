#!/usr/bin/env python3
"""Verify independent bilingual candidate structure and optional overlap against v3."""
import argparse, hashlib, json, pathlib, unicodedata
from collections import Counter, defaultdict
root = pathlib.Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--v3", type=pathlib.Path, help="Path to a checkout of the pinned v3 candidate")
args = parser.parse_args()
def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())
def load_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
m = json.loads((root/"manifest.json").read_text(encoding="utf-8"))
sources = json.loads((root/"sources.json").read_text(encoding="utf-8"))
links = json.loads((root/"split-links.json").read_text(encoding="utf-8"))
rows=[]
for f in m["files"]:
    data=(root/f["path"]).read_bytes()
    assert len(data)==f["bytes"], f["path"]
    assert hashlib.sha256(data).hexdigest()==f["sha256"], f["path"]
    assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()==f["git_blob_sha1"], f["path"]
    if f["role"]=="training":
        rs=load_rows(root/f["path"])
        assert len(rs)==f["rows"], f["path"]
        rows.extend(rs)
c=m["counts"]
assert len(rows)==c["rows"]==len({r["id"] for r in rows})==len({norm(r["prompt"]) for r in rows})
assert len({norm(r["answer"]) for r in rows})==c["unique_normalized_answers"]
assert len(sources)==c["source_references"]
for field in ("language","topic","kind","section","subtopic"):
    assert dict(Counter(r[field] for r in rows))==c[field]
groups=defaultdict(list)
for r in rows:
    assert r["schema"]=="lab.values-politics-independent.v1"
    assert r["origin"]=="independently_authored" and r["variant"]=="primary" and r["paraphrase_id"]==1
    assert r["group_id"]==r["case_id"] and r["id"]==r["case_id"]+"-"+r["language"]
    assert r["admission"]=="candidate_not_admitted" and r["split"]=="train_candidate"
    assert r["language"] in ("en","uk") and r["topic"] in ("values","politics")
    assert r["prompt"].strip() and r["answer"].strip()
    assert all(x in sources for x in r["source_refs"])
    assert r["source_refs"] or r["kind"]!="factual"
    groups[r["group_id"]].append(r)
assert len(groups)==c["authored_cases"]
for g, rs in groups.items():
    assert len(rs)==2 and {r["language"] for r in rs}=={"en","uk"}, g
    assert all(rs[0][f]==rs[1][f] for f in ("section","topic","subtopic","kind","source_refs")),g
assert len(links["clusters"])==c["co_split_clusters"]
for cluster in links["clusters"]:
    assert set(cluster["new_group_ids"])<=set(groups)
report={"ok":True,"rows":len(rows),"authored_cases":len(groups),"exact_v3_overlap":"not_checked"}
if args.v3:
    prior=load_rows(args.v3/"curated.jsonl")
    for f in sorted((args.v3/"train").glob("*.jsonl")): prior+=load_rows(f)
    assert len(prior)==c["pinned_v3_rows_compared"]
    assert not ({norm(r["prompt"]) for r in rows}&{norm(r["prompt"]) for r in prior})
    pg={r["group_id"] for r in prior}
    for cluster in links["clusters"]: assert set(cluster["v3_group_ids"])<=pg
    report["exact_v3_overlap"]=0
print(json.dumps(report))
