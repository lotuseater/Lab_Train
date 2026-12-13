#!/usr/bin/env python3
"""Structural verification only; does not certify political facts or training admission."""
import hashlib
import json
import pathlib
import unicodedata
from collections import Counter, defaultdict

root = pathlib.Path(__file__).resolve().parent
manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
for spec in manifest["files"]:
    raw = (root / spec["path"]).read_bytes()
    assert len(raw) == spec["bytes"], spec["path"]
    assert hashlib.sha256(raw).hexdigest() == spec["sha256"], spec["path"]
sources = json.loads((root / "sources.json").read_text(encoding="utf-8"))
rows = [json.loads(line) for line in (root / "train-candidates.jsonl").read_text(encoding="utf-8").splitlines()]
assert len(rows) == manifest["counts"]["rows"]
assert len({r["id"] for r in rows}) == len(rows)
norm = lambda s: " ".join(unicodedata.normalize("NFKC", s).casefold().split())
assert len({norm(r["prompt"]) for r in rows}) == len(rows)
pairs = defaultdict(list)
groups = defaultdict(set)
for r in rows:
    assert r["schema"] == "lab.values-politics-bilingual.v1"
    assert r["language"] in ("en", "uk") and r["topic"] in ("values", "politics")
    assert r["split"] == "train_candidate" and r["admission"] == "candidate_not_admitted"
    assert r["prompt"].strip() and r["answer"].strip()
    assert all(s in sources for s in r["source_refs"])
    assert r["id"] == f'{r["group_id"]}-{r["variant"]}-{r["language"]}'
    if r["kind"] == "factual":
        assert r["source_refs"], r["id"]
    pairs[r["group_id"], r["variant"]].append(r)
    groups[r["group_id"]].add(r["variant"])
for key, pair in pairs.items():
    assert len(pair) == 2 and {r["language"] for r in pair} == {"en", "uk"}, key
    for field in ("topic", "subtopic", "kind", "source_refs"):
        assert pair[0][field] == pair[1][field], (key, field)
for group, variants in groups.items():
    assert variants == ({"a", "b"} if group.startswith("vp26-cf-") else {"primary"}), group
assert len(pairs) == manifest["counts"]["bilingual_question_pairs"]
assert len(groups) == manifest["counts"]["semantic_groups"]
for key in ("language", "topic", "kind", "subtopic"):
    assert dict(Counter(r[key] for r in rows)) == manifest["counts"][key], key
print(json.dumps({"ok": True, "rows": len(rows), "pairs": len(pairs), "groups": len(groups), "scope": "structural only"}))
