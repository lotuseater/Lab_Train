"""Build bilingual short-form writer supervision on new matched train worlds."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
import gzip
import json
import random
import re

HERE=Path(__file__).resolve().parent
FORMS={"r_fact":("who","trait"),"r_not":("who","trait"),"r_if":("trait","trait2"),
       "r_and":("trait","trait2","trait3"),"q_logic":("who","trait")}
NAMES="Sava Nadiia Remi Taras Elin Marta Nadia Danilo Vera Lilia Nour Iryna Mykola Vira Pavel Oryna Daria Mira Toma Lida Lina Oles Lesia Lev Rima".split()
TAGS="Rook Loam Lantern Rye Silk Clover Pearl Larch Sedge Garnet Badger Aspen Dawn Chive Agate Flax Kestrel Peach Laurel Birch Saffron Wheat Quince Amber Linen Moss Poppy Coral Onyx Sorrel Slate Acorn Sage Juniper Thyme Jasper Topaz Ember Cedar Walnut Sable Orchid Apricot Clay Opal Quartz Flint".split()
LABELS=("true","false","unknown")


def digest(x):
    return sha256(x).hexdigest()


def encode(rows):
    return gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n"
                                  for r in rows).encode(),mtime=0)


def load(raw):
    return [json.loads(s) for s in gzip.decompress(raw).splitlines()]


def authored():
    output=defaultdict(dict)
    for line in (HERE/"surfaces.txt").read_text().splitlines():
        if line.startswith("#"):
            continue
        key,*forms=line.split("|")
        domain,lang=key.split("/")
        output[domain][lang]=dict(zip(FORMS,forms,strict=True))
    assert len(output)==8 and all(set(v)=={"en","uk"} for v in output.values())
    return output


def exhaustive(records,question):
    """Independent open-world truth table for each person, including peers."""
    names=sorted({fields["who"] for op,fields in [*records,question] if "who" in fields})
    traits=sorted({v for op,fields in [*records,question] for k,v in fields.items() if k!="who"})
    n=1<<len(traits)
    full=(1<<n)-1
    masks={}
    for i,key in enumerate(traits):
        span=1<<i
        masks[key]=full//((1<<(2*span))-1)*(((1<<span)-1)<<span)
    base=full
    for op,f in records:
        if op=="r_if":
            base &= (full^masks[f["trait"]]) | masks[f["trait2"]]
        elif op=="r_and":
            base &= full^(masks[f["trait"]]&masks[f["trait2"]]&(full^masks[f["trait3"]]))
    by_name=dict.fromkeys(names,base)
    for op,f in records:
        if op in ("r_fact","r_not"):
            mask=masks[f["trait"]]
            by_name[f["who"]] &= mask if op=="r_fact" else full^mask
    assert all(by_name.values())
    has=bool(by_name[question[1]["who"]]&masks[question[1]["trait"]])
    lacks=bool(by_name[question[1]["who"]]&(full^masks[question[1]["trait"]]))
    return "unknown" if has and lacks else "true" if has else "false"


def row_clause(op,*words):
    return [op,dict(zip(FORMS[op],(w.lower() for w in words),strict=True))]


def make_world(domain,terms,n):
    rng=random.Random(f"lab-14117/{domain}/{n}")
    people=rng.sample(NAMES,3)
    root,stop,quiet,target,pivot,hook,side,permit,untouched=rng.sample(TAGS,9)
    fixed=[row_clause("r_if",target,stop),row_clause("r_if",quiet,hook)]
    if n%4==0:
        fixed+= [row_clause("r_if",root,target)]
    elif n%4==1:
        fixed+= [row_clause("r_if",root,pivot),row_clause("r_if",pivot,target)]
    elif n%4==2:
        fixed+= [row_clause("r_if",root,pivot),row_clause("r_if",root,side),
                 row_clause("r_and",pivot,side,target)]
    else:
        fixed+= [row_clause("r_if",root,pivot),row_clause("r_and",pivot,permit,target)]
        fixed+= [row_clause("r_fact",person,permit) for person in people]
    if n%3==0:
        fixed.append(row_clause("r_if",hook,untouched))
    # Place the signed facts at independently shuffled positions.
    descriptors=list(enumerate(fixed))+[(len(fixed)+i,[] ) for i in range(3)]
    rng.shuffle(descriptors)
    q=row_clause("q_logic",people[0],target)
    world="dose14117-"+digest(f"{domain}/{n}".encode())[:16]
    tags={x.lower():x for x in [*people,root,stop,quiet,target,pivot,hook,side,permit,untouched]}
    for variation in range(3):
        subject_facts=[row_clause("r_fact",people[(-variation)%3],root),
                       row_clause("r_not",people[(1-variation)%3],stop),
                       row_clause("r_fact",people[(2-variation)%3],quiet)]
        records=[clause or subject_facts[i-len(fixed)] for i,clause in descriptors]
        answer=exhaustive(records,q)
        assert answer==LABELS[variation]
        formal="; ".join(f"{op}({', '.join(f.values())})" for op,f in [*records,q])
        for lang,forms in terms.items():
            prompt=""
            ends=[]
            for op,f in [*records,q]:
                vals={"who":tags[f["who"]],"a":tags[f["trait"]]} if "who" in f else {
                    "a":tags[f["trait"]],"b":tags[f["trait2"]],"c":tags.get(f.get("trait3"),"")}
                sentence=forms[op].format(**vals)
                assert all(re.search(r"\b"+re.escape(x)+r"\b",sentence,re.IGNORECASE) for x in f.values())
                prompt += (" " if prompt else "") + sentence
                ends.append(len(prompt.encode()))
            prompt += "\nAnswer:" if lang=="en" else "\nВідповідь:"
            yield dict(id=world+f"/{lang}/{variation+1}",world_id=world,split="train",subject="logic",
                       language=lang,surface_family=f"{lang}/{domain}",depth_variant=n%4,pair=n//2,
                       answer=answer,formal=f"{formal} => {answer}.",prompt=prompt,statements=records,
                       statement_ends=ends[:-1],question=q,question_end=ends[-1])


def verify(rows):
    worlds=defaultdict(list)
    assert len(rows)==768 and len({r["prompt"] for r in rows})==len(rows)
    for r in rows:
        worlds[r["world_id"]].append(r)
        assert r["split"]=="train"
    assert len(worlds)==128
    for group in worlds.values():
        assert len(group)==6 and len({tuple(r["question"][1].values()) for r in group})==1
        for lang in ("en","uk"):
            arm=[r for r in group if r["language"]==lang]
            assert {r["answer"] for r in arm}==set(LABELS)
            bag={tuple(sorted(Counter(re.findall(r"\w+",r["prompt"].casefold())).items())) for r in arm}
            assert len(bag)==1
        for label in LABELS:
            assert len({r["formal"] for r in group if r["answer"]==label})==1
    return worlds


def build(out):
    authored_families=authored()
    rows=[r for domain,n in product(authored_families,range(16)) for r in make_world(domain,authored_families[domain],n)]
    worlds=verify(rows)
    out.mkdir()
    raw=encode(rows)
    (out/"train.jsonl.gz").write_bytes(raw)
    summary=dict(train_only=True,rows=len(rows),worlds=len(worlds),format="Native B2/C full formal row",
                 input_sha256=digest(raw),whole_world_labels_and_word_bag_checked=128,
                 exhaustive_boolean_truth_table_rows=len(rows),authored_families=16,
                 language_label_counts={f"{lang}/{label}":n for (lang,label),n in sorted(Counter(
                     (r["language"],r["answer"]) for r in rows).items())})
    (out/"TRAIN.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    build(cli.parse_args().out)
