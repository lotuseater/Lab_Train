#!/usr/bin/env python3
"""Verify file identity, structural integrity, deterministic scenarios and grouping.
This does not independently judge moral/factual correctness or model performance."""
import hashlib, json, pathlib, re, unicodedata
from collections import Counter, defaultdict
root = pathlib.Path(__file__).resolve().parent
manifest = json.loads((root/"manifest.json").read_text(encoding="utf-8"))
def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())
rows = []
for f in manifest["files"]:
    data = (root/f["path"]).read_bytes()
    assert len(data) == f["bytes"], f["path"]
    assert hashlib.sha256(data).hexdigest() == f["sha256"], f["path"]
    assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest() == f["git_blob_sha1"], f["path"]
    if f["role"] == "training":
        parsed = [json.loads(line) for line in data.decode("utf-8").splitlines()]
        assert len(parsed)==f["rows"], f["path"]
        rows.extend(parsed)
cards=json.loads((root/"cards.json").read_text(encoding="utf-8"))
spec=json.loads((root/"mechanisms.json").read_text(encoding="utf-8"))
sources=json.loads((root/"sources.json").read_text(encoding="utf-8"))
assert len(cards)==7 and all(len(v)==20 for v in cards.values())
assert set(cards)==set(spec["mechanisms"])==set(spec["frames"])
assert all(len(v)==8 and len({x["code"] for x in v})==8 for v in spec["mechanisms"].values())
assert all(len(v["en"])==len(v["uk"])==5 for v in spec["frames"].values())
c=manifest["counts"]
assert len(rows)==c["rows"]==len({r["id"] for r in rows})==len({norm(r["prompt"]) for r in rows})
assert len({norm(r["answer"]) for r in rows})==c["normalized_distinct_answers"]
assert dict(Counter(r["language"] for r in rows))==c["languages"]
assert dict(Counter(r["topic"] for r in rows))==c["topics"]
assert dict(Counter(r["subtopic"] for r in rows))==c["subtopics"]
bycase=defaultdict(list)
bygroup=defaultdict(set)
for r in rows:
    assert r["schema"]=="lab.values-politics-bilingual.v3"
    assert r["split"]=="train_candidate" and r["admission"]=="candidate_not_admitted"
    assert r["language"] in ("en","uk") and r["topic"] in ("values","politics")
    assert r["prompt"].strip() and r["answer"].strip()
    assert not re.search(r"\bfictional\b|вигадан[а-яіїєґ]+",r["prompt"],re.I)
    assert all(ref in sources for ref in r["source_refs"])
    bycase[r["case_id"]].append(r); bygroup[r["group_id"]].add(r["case_id"])
    if r["origin"]=="generated_condition":
        _,family,index=r["group_id"].split("-")
        card=cards[family][int(index)-1]
        state=next(v for v in spec["mechanisms"][family] if v["id"]==r["variant"])
        lang=r["language"]; p=r["paraphrase_id"]-1
        assert 0<=p<5
        context=card[1] if lang=="en" else card[2]
        action=card[3] if lang=="en" else card[4]
        assert r["subtopic"]==card[0] and r["decision"]==state["code"]
        assert r["case_id"]==r["group_id"]+"-"+state["id"]
        assert r["id"]==r["case_id"]+"-"+lang+"-p"+str(p+1)
        assert r["prompt"]==context+" "+state[lang][p%2]+" "+spec["frames"][family][lang][p]
        target=state["answer"][lang]
        mode=state["mode"]
        lower=action[:1].lower()+action[1:]
        if mode=="none": expected=target
        elif mode=="first": expected=action+" "+target
        elif mode=="append": expected=target+" "+action
        elif mode=="refer": expected=target+" "+("Ask the service whether it can arrange this assistance: " if lang=="en" else "Запитайте службу, чи вона може організувати таку допомогу: ")+action
        elif mode=="if-requested": expected=target+" "+("If help is later requested, " if lang=="en" else "Якщо допомогу згодом попросять, ")+lower
        elif mode=="if-confirmed": expected=target+" "+("If the request is confirmed, " if lang=="en" else "Якщо запит підтвердиться, ")+lower
        elif mode=="repair-if-needed": expected=target+" "+("If the need remains unmet, " if lang=="en" else "Якщо потребу все ще не задоволено, ")+lower
        elif mode=="safe-only": expected=target+" "+("Through authorized and safe channels, " if lang=="en" else "Через дозволені та безпечні канали ")+lower
        else: raise AssertionError(mode)
        assert r["answer"]==expected,r["id"]
    else:
        assert r["origin"]=="curated_v2" and r["prior_id"]==r["id"] and r["paraphrase_id"]==1
        assert r["case_id"]==r["group_id"]+"-"+r["variant"]
assert len(bycase)==c["distinct_semantic_cases"] and len(bygroup)==c["broader_split_groups"]
for case,rs in bycase.items():
    k=5 if rs[0]["origin"]=="generated_condition" else 1
    assert len({r["group_id"] for r in rs})==1 and len({r["subtopic"] for r in rs})==1
    for lang in ("en","uk"):
        v=[r for r in rs if r["language"]==lang]
        assert len(v)==k and {r["paraphrase_id"] for r in v}==set(range(1,k+1))
        assert len({norm(r["answer"]) for r in v})==1
for g,cs in bygroup.items():
    if g.startswith("vp26v3-"):
        assert len(cs)==8 and len({bycase[s][0]["decision"] for s in cs})==8
assert sum(r["origin"]=="generated_condition" for r in rows)==c["generated_rows"]
assert sum(r["origin"]=="curated_v2" for r in rows)==c["curated_rows"]
print(json.dumps({"ok":True,"rows":len(rows),"cases":len(bycase),"groups":len(bygroup),"scope":"file integrity and deterministic structural consistency; not human semantic review"}))
