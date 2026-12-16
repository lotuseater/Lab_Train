import hashlib,json,pathlib,unicodedata
from collections import Counter,defaultdict
p=pathlib.Path(__file__).resolve().parent
m=json.loads((p/"manifest.json").read_text(encoding="utf-8"))
for f in m["files"]:
    b=(p/f["path"]).read_bytes()
    assert len(b)==f["bytes"] and hashlib.sha256(b).hexdigest()==f["sha256"],f["path"]
rs=[json.loads(x) for x in (p/"train-candidates.jsonl").read_text(encoding="utf-8").splitlines()]
sources=json.loads((p/"sources.json").read_text(encoding="utf-8"))
audit=[json.loads(x) for x in (p/"review-v1.jsonl").read_text(encoding="utf-8").splitlines()]
norm=lambda s:" ".join(unicodedata.normalize("NFKC",s).casefold().split())
assert len(rs)==m["counts"]["rows"]==len({r["id"] for r in rs})==len({norm(r["prompt"]) for r in rs})
pairs=defaultdict(list)
groups=defaultdict(set)
for r in rs:
    assert r["split"]=="train_candidate" and r["admission"]=="candidate_not_admitted"
    assert r["answer"].strip() and r["prompt"].strip()
    assert all(s in sources for s in r["source_refs"])
    assert r["kind"]!="factual" or r["source_refs"]
    pairs[r["group_id"],r["variant"]].append(r)
    groups[r["group_id"]].add(r["variant"])
for k, pair in pairs.items():
    assert len(pair)==2 and {r["language"] for r in pair}=={"en","uk"},k
    assert all(pair[0][f]==pair[1][f] for f in ("topic","kind","subtopic","source_refs"))
for g,v in groups.items():
    assert v==({"a","b"} if g.startswith("vp26-cf-") else {"primary"}),g
assert len(groups)==m["counts"]["semantic_groups"] and len(pairs)==m["counts"]["bilingual_question_pairs"]
for k in ("language","topic","kind"):
    assert dict(Counter(r[k] for r in rs))==m["counts"][k]
assert {r["prior_id"] for r in rs if r["language"]=="en" and r["prior_id"]}=={a["prior_id"] for a in audit}
assert len(audit)==77
print(json.dumps({"ok":True,"rows":len(rs),"groups":len(groups),"scope":"structure and integrity only"}))
