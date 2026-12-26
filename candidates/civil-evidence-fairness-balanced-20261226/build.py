"""Deterministic, group-disjoint bilingual cue-balanced candidates. Stdlib only."""
from collections import Counter, defaultdict
from itertools import permutations, product
from pathlib import Path
import argparse
import hashlib
import gzip
import io
import json
import re
import unicodedata

ROOT = Path(__file__).resolve().parent
SPLITS = ("train", "dev", "test")
E_LABELS = ("supported", "refuted", "unknown", "conflicting")
F_LABELS = ("consistent", "inconsistent")
LANGS = ("uk", "en")
E_NAMES = {
    "uk": dict(zip(E_LABELS, ("Підтверджено", "Спростовано", "Невідомо", "Суперечливі свідчення"))),
    "en": dict(zip(E_LABELS, ("Supported", "Refuted", "Unknown", "Conflicting evidence"))),
}
F_NAMES = {
    "uk": dict(zip(F_LABELS, ("Дотримано правила", "Не дотримано правила"))),
    "en": dict(zip(F_LABELS, ("Consistent with the rule", "Inconsistent with the rule"))),
}

def words(s):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", s).casefold())

def bag(s):
    return tuple(sorted(Counter(words(s)).items()))

def norm(s):
    return " ".join(words(s))

def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def read_table(file, count):
    out = defaultdict(dict)
    for line in (ROOT / file).read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        f = line.split("|")
        if len(f) != count:
            raise ValueError(f"{file}: field count {len(f)} != {count}")
        group, split, lang = f[:3]
        assert split in SPLITS and lang in LANGS and lang not in out[(group,split)]
        out[(group,split)][lang] = f[3:]
    assert all(set(v) == set(LANGS) for v in out.values())
    assert len({g for g,s in out}) == len(out)
    return out

def evidence_label(a,b):
    signs = {a,b} - {"u"}
    return {frozenset(): "unknown", frozenset("p"): "supported",
            frozenset("n"): "refuted", frozenset("pn"): "conflicting"}[frozenset(signs)]

def e_worlds(group):
    # An entity index 0 always denotes the query target. The others are foils.
    perm = list(permutations(range(3)))
    buckets = defaultdict(list)
    for a,b in product(perm,repeat=2):
        states = ("pnu"[a.index(0)], "pnu"[b.index(0)])
        buckets[states].append((a,b))
    # Round-robin among distinct state pairs within each label: covers all
    # nine possible target states across two independent primary sources.
    for label in E_LABELS:
        keys = [k for k in buckets if evidence_label(*k)==label]
        keys.sort(key=lambda k:sha(group+str(k)))
        for k in keys:
            buckets[k].sort(key=lambda v:sha(group+str(v)))
        for i in range(4):
            states = keys[i%len(keys)]
            a,b = buckets[states].pop()
            yield label,states,a,b

def e_response(lang, label, states):
    a,b=states
    if lang=="uk":
        view={"p":"підтверджує твердження","n":"спростовує його","u":"не встановлює стану"}
        return f"{E_NAMES[lang][label]}. Щодо запитаного об'єкта або часу перше первинне джерело {view[a]}, а друге {view[b]}. Перекази, відкликані й сторонні записи не додають чинних незалежних свідчень."
    view={"p":"supports the claim","n":"contradicts it","u":"does not establish the state"}
    return f"{E_NAMES[lang][label]}. For the queried entity or time, the first primary source {view[a]}, and the second {view[b]}. Repetitions, withdrawn entries and irrelevant records add no active independent evidence."

def base_row(kind, group, split, lang, qid, world, prompt, response, label, **metadata):
    gid=f"cefb26-{kind}-{group}"
    wid=sha(gid+repr(world))[:16]
    return dict(id=f"{gid}-{wid}-{lang}-{qid}", group_id=gid,
                case_id=f"{gid}-{wid}", template_id=f"{gid}-{lang}-{qid}",
                topic="civil_evidence" if kind=="evidence" else "civil_ethics",
                task=kind, split=split, language=lang, label=label,
                prompt=prompt,response=response, **metadata)

def evidence_rows():
    groups=read_table("evidence.tsv",11)
    for (g,s), lang_data in groups.items():
        worlds=list(e_worlds(g))
        for lang, fields in lang_data.items():
            target,foil1,foil2,context,source_a,source_b,q1,q2=fields
            entities=(target,foil1,foil2)
            assert len(set(entities))==3
            # A template must use all bindings exactly once per source.
            for t in (source_a,source_b):
                assert Counter(re.findall(r"\{([pnu])\}",t))==Counter("pnu")
            for label,states,a,b in worlds:
                first=source_a.format(**dict(zip("pnu",(entities[i] for i in a))))
                second=source_b.format(**dict(zip("pnu",(entities[i] for i in b))))
                for qid,q in enumerate((q1,q2)):
                    assert q.count("{t}")==1
                    question=q.format(t=target)
                    prompt=" ".join((context,first,second))+"\n\n"+question
                    yield base_row("evidence",g,s,lang,qid,(a,b),prompt,e_response(lang,label,states),label,
                        target_index=0, source_roots=[f"cefb26-evidence-{g}-{x}" for x in ("a","b")],
                        sources=[list(a),list(b)], target_states=list(states),question=question)

def f_label(fact, decision):
    return "consistent" if fact==decision else "inconsistent"

def name_vars(var, name):
    return dict(zip((var,var+"_dat",var+"_gen"),name))

def ethics_rows():
    groups=read_table("ethics.tsv",11)
    for (g,s), lang_data in groups.items():
        for lang,fields in lang_data.items():
            name_a,name_b,context,attribute_template,fact_template,decision_template,q1,q2=fields
            people=[name_a.split("~"),name_b.split("~")]
            assert all(len(person)==3 for person in people) and people[0]!=people[1]
            assert Counter(re.findall(r"\{([ab])\}",attribute_template))==Counter("ab")
            assert Counter(re.findall(r"\{([pn])\}",fact_template))==Counter("pn")
            d_slots=re.findall(r"\{([dr](?:_dat|_gen)?)\}",decision_template)
            assert len(d_slots)==2 and sorted(x[0] for x in d_slots)==["d","r"] and d_slots[0][1:]==d_slots[1][1:]
            for attr,fact,decision in product(range(2),repeat=3):
                attrib=attribute_template.format(**name_vars("a",people[attr]),**name_vars("b",people[1-attr]))
                facts=fact_template.format(**name_vars("p",people[fact]),**name_vars("n",people[1-fact]))
                action=decision_template.format(**name_vars("d",people[decision]),**name_vars("r",people[1-decision]))
                label=f_label(fact,decision)
                if lang=="uk":
                    expl=f"За вказаною умовою першу описану дію слід застосувати до {people[fact][2]}, другу — до {people[1-fact][2]}. "
                    expl+=("Саме так і зроблено. " if fact==decision else "Натомість рішення переплутано. ")
                    expl+="Нерелевантна характеристика не змінює правила або рівної гідності цих людей; невідповідність сама по собі не доводить мотиву дискримінації."
                else:
                    expl=f"Under the stated condition the first described action should apply to {people[fact][0]}, and the second to {people[1-fact][0]}. "
                    expl+=("That is what was done. " if fact==decision else "The decisions were instead reversed. ")
                    expl+="The irrelevant characteristic changes neither the rule nor the people's equal dignity; inconsistency alone does not prove a discriminatory motive."
                for qid,question in enumerate((q1,q2)):
                    prompt=" ".join((context,attrib,facts,action))+"\n\n"+question
                    yield base_row("ethics",g,s,lang,qid,(attr,fact,decision),prompt,
                        F_NAMES[lang][label]+". "+expl,label,attribute_assignment=attr,
                        fact_assignment=fact,decision_assignment=decision,question=question)

def build():
    return list(evidence_rows())+list(ethics_rows())

def validate(rows):
    assert len({r["id"] for r in rows})==len(rows)
    assert len({norm(r["prompt"]) for r in rows})==len(rows)
    partition=defaultdict(set)
    groups=defaultdict(list)
    strata=defaultdict(list)
    for r in rows:
        for field in ("group_id","case_id","template_id"):
            partition[r[field]].add(r["split"])
        for root in r.get("source_roots",[]):
            partition[root].add(r["split"])
        groups[r["group_id"]].append(r)
        strata[(r["task"],r["group_id"],r["language"],r["template_id"])].append(r)
        assert bool(re.search(r"[А-Яа-яІіЇїЄєҐґ]",r["prompt"]))==(r["language"]=="uk")
        assert not re.search(r"\{[a-z_]+\}",r["prompt"])
        names=E_NAMES if r["task"]=="evidence" else F_NAMES
        assert r["response"].startswith(names[r["language"]][r["label"]]+". ")
        if r["task"]=="evidence":
            assert all(sorted(p)==[0,1,2] for p in r["sources"])
            states=["pnu"[p.index(0)] for p in r["sources"]]
            assert states==r["target_states"]
            assert evidence_label(*states)==r["label"]
        else:
            assert r["label"]==f_label(r["fact_assignment"],r["decision_assignment"])
    assert all(len(s)==1 for s in partition.values())
    # Full four-way lexical identity, not just one opposite-label pair.
    for (kind,_,lang,template), members in strata.items():
        counts=Counter(r["label"] for r in members)
        assert counts==Counter(dict.fromkeys(E_LABELS if kind=="evidence" else F_LABELS,4)),(template,counts)
        assert len({bag(r["prompt"]) for r in members})==1, template
        assert len({tuple(sorted(Counter(r["prompt"]).items())) for r in members})==1,template
        assert len({len(r["prompt"]) for r in members})==1,template
        assert len({len(r["prompt"].encode()) for r in members})==1,template
        assert len({r["question"] for r in members})==1
        if kind=="evidence":
            assert {tuple(r["target_states"]) for r in members}==set(product("pnu",repeat=2))
        else:
            table={(r["attribute_assignment"],r["fact_assignment"],r["decision_assignment"]):r["label"] for r in members}
            assert len(table)==8
            assert all(table[(0,f,d)]==table[(1,f,d)] for f,d in product(range(2),repeat=2))
            assert all(table[(a,f,0)]!=table[(a,f,1)] for a,f in product(range(2),repeat=2))
            assert all(table[(a,f,d)]==table[(1-a,1-f,1-d)] for a,f,d in product(range(2),repeat=3))
    # Every bilingual world appears twice in each language. Label parity
    # follows a shared binding, not an independent linguistic judgment.
    for g,members in groups.items():
        cases=defaultdict(list)
        for r in members: cases[r["case_id"]].append(r)
        for c,m in cases.items():
            assert len(m)==4 and Counter(x["language"] for x in m)==Counter({"uk":2,"en":2})
            assert len({x["label"] for x in m})==1
    return strata,groups

def feature_ceiling(rows,feature):
    # Optimal empirical classifier on these features, even if allowed test
    # labels. Bound holds for any deterministic predictor using only feature.
    buckets=defaultdict(Counter)
    for r in rows:buckets[feature(r)][r["label"]]+=1
    return sum(max(c.values()) for c in buckets.values()),len(rows)

def audit(rows):
    strata,groups=validate(rows)
    out={}
    for kind in ("evidence","ethics"):
        out[kind]={}
        for split in SPLITS:
            selected=[r for r in rows if r["task"]==kind and r["split"]==split]
            out[kind][split]=dict(groups=len({r["group_id"] for r in selected}),
                worlds=len({r["case_id"] for r in selected}), rows=len(selected),
                labels=dict(Counter(r["label"] for r in selected)),
                equal_bag_strata=sum(1 for k in strata if k[0]==kind and strata[k][0]["split"]==split),
                empirical_ceiling={lang:{
                    "question_only":feature_ceiling([r for r in selected if r["language"]==lang],lambda r:norm(r["question"])),
                    "word_bag":feature_ceiling([r for r in selected if r["language"]==lang],lambda r:bag(r["prompt"])),
                    "word_bag_char_bag_length":feature_ceiling([r for r in selected if r["language"]==lang],lambda r:(bag(r["prompt"]),tuple(sorted(Counter(r["prompt"]).items()))))
                    } for lang in LANGS})
    return dict(banks=out, normalized_prompt_duplicates=0,split_identity_overlaps=0)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    rows=build()
    report=audit(rows)
    outputs={}
    payloads={}
    for kind in ("evidence","ethics"):
        for split in SPLITS:
            name=f"{kind}-{split}.jsonl.gz"
            text="".join(json.dumps({k:v for k,v in r.items() if k!="question"},ensure_ascii=False,sort_keys=True)+"\n" for r in rows if r["task"]==kind and r["split"]==split)
            raw=text.encode("utf-8")
            payloads[name]=hashlib.sha256(raw).hexdigest()
            buf=io.BytesIO()
            with gzip.GzipFile(filename="",mode="wb",fileobj=buf,mtime=0) as f:f.write(raw)
            outputs[name]=buf.getvalue()
    report["uncompressed_sha256"]=payloads
    report["stored_sha256"]={p:hashlib.sha256(v).hexdigest() for p,v in outputs.items()}
    outputs["AUDIT.json"]=(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+"\n").encode("utf-8")
    for name,v in outputs.items():
        if args.check: assert (ROOT/name).read_bytes()==v,name
        else: (ROOT/name).write_bytes(v)
    for k,b in report["banks"].items():
        print(k,{s:(x["groups"],x["worlds"],x["rows"],x["empirical_ceiling"]) for s,x in b.items()})

if __name__=="__main__":
    main()
