"""Materialise and audit the authored bilingual pilot. Python stdlib only."""
import argparse
import collections
import hashlib
import json
import math
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPLITS = ("train", "dev", "test")
LABELS = ("supported", "refuted", "unknown", "conflicting")
NAMES = {
    "uk": dict(zip(LABELS, ("Підтверджено", "Спростовано", "Невідомо", "Суперечливі свідчення"))),
    "en": dict(zip(LABELS, ("Supported", "Refuted", "Unknown", "Conflicting evidence"))),
}

def words(s):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", s).casefold())

def norm(s):
    return " ".join(words(s))

def oracle(origins):
    # Distinct active relevant original observations. Repeated copies and
    # withdrawn/irrelevant reports are excluded by the manual annotations.
    roots = {}
    for item in origins:
        assert re.fullmatch(r"[a-z][+-]", item), item
        assert item[0] not in roots, "duplicate or inconsistent origin"
        roots[item[0]] = item[1]
    signs = set(roots.values())
    return {frozenset(): "unknown", frozenset("+"): "supported",
            frozenset("-"): "refuted", frozenset("+-"): "conflicting"}[frozenset(signs)]

def load_groups():
    groups = {}
    current = None
    for line in (ROOT / "cases.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("|")
        if line.startswith("@"):
            group, split, mechanism, uk, en, qu, qe, qu2, qe2 = parts
            group = group[1:]
            assert group not in groups and split in SPLITS
            current = groups[group] = dict(group=group, split=split, mechanism=mechanism,
                context={"uk": uk, "en": en}, questions={"uk": [qu, qu2], "en": [qe, qe2]}, cases={})
        else:
            label, origin, uk, en, ru, re_ = parts
            assert current is not None and label in LABELS and label not in current["cases"]
            roots = origin.split(",") if origin else []
            assert oracle(roots) == label, (current["group"], label)
            current["cases"][label] = dict(roots=roots, evidence={"uk":uk,"en":en}, rationale={"uk":ru,"en":re_})
    return list(groups.values())

def materialize(groups):
    rows = []
    for g in groups:
        assert set(g["cases"]) == set(LABELS)
        for label, c in g["cases"].items():
            for lang in ("uk", "en"):
                for form, q in enumerate(g["questions"][lang]):
                    group = "cec26-" + g["group"]
                    opaque=hashlib.sha256((group+":"+label).encode()).hexdigest()[:12]
                    rows.append(dict(id=f"{group}-{opaque}-{lang}-{form}", group_id=group,
                        case_id=f"{group}-{opaque}", template_id=f"{group}-{lang}-{form}",
                        source_roots=[f"{group}-{x[0]}" for x in c["roots"]],
                        language=lang, topic="civil_evidence", split=g["split"], mechanism=g["mechanism"],
                        prompt=f'{g["context"][lang]} {c["evidence"][lang]}\n\n{q}',
                        response=f'{NAMES[lang][label]}. {c["rationale"][lang]}',
                        label=label, active_origins=c["roots"], question=q))
    return rows

def shingles(s, n=5):
    w=words(s)
    return set(zip(*(w[i:] for i in range(n))))

def max_cross_similarity(rows):
    # All within-group near repeats are intentional; compare only across splits.
    pairs = [(r, shingles(r["prompt"])) for r in rows]
    maximum = 0.0
    for i,(a,x) in enumerate(pairs):
        for b,y in pairs[i+1:]:
            if a["split"] == b["split"] or a["language"] != b["language"]:
                continue
            maximum=max(maximum, len(x&y)/max(1,len(x|y)))
    return maximum

def shortcut(rows, mode):
    # Held groups only, no re-tuning on held data. Unigram multinomial NB.
    train=[r for r in rows if r["split"]=="train"]
    def features(r):
        text=r["question"] if mode=="question_only" else r["prompt"]
        w=words(text)
        if mode=="surface":
            return [f"len:{len(w)//10}", f"neg:{sum(x in {'не','ні','not','no','none','neither'} for x in w)}"]
        return w
    counts={l:collections.Counter() for l in LABELS}
    for r in train:
        counts[r["label"]].update(features(r))
    vocab=set().union(*(set(c) for c in counts.values()))
    denom={l:sum(c.values())+len(vocab) for l,c in counts.items()}
    def predict(r):
        w=[x for x in features(r) if x in vocab]
        return max(LABELS, key=lambda l:sum(math.log((counts[l][x]+1)/denom[l]) for x in w))
    out={}
    for split in ("dev","test"):
        for lang in ("uk","en"):
            subset=[r for r in rows if r["split"]==split and r["language"]==lang]
            out[f"{split}_{lang}"]=[sum(predict(r)==r["label"] for r in subset),len(subset)]
    return out

def audit(rows):
    assert len({r["id"] for r in rows})==len(rows)
    assert len({norm(r["prompt"]) for r in rows})==len(rows)
    for field in ("group_id","case_id","template_id"):
        memberships=collections.defaultdict(set)
        for r in rows: memberships[r[field]].add(r["split"])
        assert all(len(s)==1 for s in memberships.values()), field
    roots=collections.defaultdict(set)
    groups=collections.defaultdict(list)
    for r in rows:
        assert r["label"]==oracle(r["active_origins"])
        assert r["response"].startswith(NAMES[r["language"]][r["label"]]+". ")
        assert len(r["prompt"].splitlines())==3 and len(r["response"])>20
        script=bool(re.search(r"[А-Яа-яІіЇїЄєҐґ]",r["prompt"]))
        assert script==(r["language"]=="uk"), r["id"]
        for root in r["source_roots"]: roots[root].add(r["split"])
        groups[r["group_id"]].append(r)
    assert all(len(s)==1 for s in roots.values())
    for group, members in groups.items():
        assert len(members)==16, group
        assert collections.Counter((r["label"],r["language"]) for r in members)=={
            (l,lang):2 for l in LABELS for lang in ("uk","en")}
        for lang in ("uk","en"):
            for q in {r["question"] for r in members if r["language"]==lang}:
                assert {r["label"] for r in members if r["question"]==q and r["language"]==lang}==set(LABELS)
    minimal_pairs=0
    for members in groups.values():
        if not members[0]["mechanism"].startswith("minimal-"): continue
        for lang in ("uk","en"):
            for template in {r["template_id"] for r in members if r["language"]==lang}:
                pair={r["label"]:r for r in members if r["template_id"]==template}
                assert collections.Counter(words(pair["supported"]["prompt"])) == collections.Counter(words(pair["refuted"]["prompt"]))
                assert pair["supported"]["prompt"] != pair["refuted"]["prompt"]
                minimal_pairs+=1
    similarity=max_cross_similarity(rows)
    assert similarity<.25, similarity
    return dict(groups={s:len({r["group_id"] for r in rows if r["split"]==s}) for s in SPLITS},
        rows={s:sum(r["split"]==s for r in rows) for s in SPLITS},
        labels={s:dict(collections.Counter(r["label"] for r in rows if r["split"]==s)) for s in SPLITS},
        exact_normalized_prompt_duplicates=0, equal_bag_opposite_label_pairs=minimal_pairs, cross_split_shared_group_case_template_or_root=0,
        max_cross_split_word5_jaccard=similarity,
        shortcuts={m:shortcut(rows,m) for m in ("question_only","surface","unigram")})

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    rows=materialize(load_groups())
    report=audit(rows)
    blobs={}
    for s in SPLITS:
        blobs[s+".jsonl"]="".join(json.dumps({k:v for k,v in r.items() if k!="question"},ensure_ascii=False,sort_keys=True)+"\n" for r in rows if r["split"]==s)
    report["sha256"]={k:hashlib.sha256(v.encode()).hexdigest() for k,v in blobs.items()}
    blobs["AUDIT.json"]=json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n"
    for k,v in blobs.items():
        path=ROOT/k
        if args.check: assert path.read_bytes()==v.encode(), k
        else: path.write_bytes(v.encode())
    print(json.dumps(report,indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
