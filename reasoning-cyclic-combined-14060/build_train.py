"""Render a balanced, Native-compatible train-only view of pinned #481 worlds."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
import gzip
import json
import random
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT481 = "reasoning-cyclic-implications-20270101"
PIN481 = "4337a41660163fbab338f4f07a25c0575fe8436d"
ROLES = {"r_if":("trait","trait2"),"r_fact":("who","trait"),"r_not":("who","trait"),"q_logic":("who","trait")}


def blob(repo, revision, path):
    return subprocess.check_output(["git","-C",repo,"show",f"{revision}:{path}"])


def digest(raw):
    return sha256(raw).hexdigest()


def load(raw):
    return [json.loads(line) for line in gzip.decompress(raw).splitlines()]


def encode(rows):
    return gzip.compress("".join(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n"
                                 for row in rows).encode(),mtime=0)


def imports(repo):
    helper = repo / ROOT481
    sys.path.insert(0, str(helper.resolve()))
    from build import graph_key
    from verify import oracle,parse,cyclic_vertices
    return graph_key,oracle,parse,cyclic_vertices


def styles():
    groups=defaultdict(list)
    for line in (HERE/"surfaces.txt").read_text().splitlines():
        if line.startswith("#"):
            continue
        name,*forms=line.split("|")
        split,lang,family=name.split("/")
        assert len(forms)==4
        groups[split,lang].append((family,dict(zip(("r_fact","r_not","r_if","q_logic"),forms,strict=True))))
    return groups


def render(group, selected, side, family_index, library, parse, truth):
    bank=[]
    key_id=group[0]["world_id"]
    assert len({r["world_id"] for r in group})==1
    for lang in ("en","uk"):
        available=library[side,lang]
        family, surfaces=available[family_index%len(available)]
        for raw in selected:
            statements,question,answer=parse(raw["formal"])
            assert truth(statements,question)==answer
            prompt=""
            ends=[]
            clauses=[*statements,("q_logic",*question)]
            wire=[]
            for op,a,b in clauses:
                values={"a":a.title(),"b":b.title()} if op=="r_if" else {"who":a.title(),"a":b.title()}
                sentence=surfaces[op].format(**values)
                assert all(re.search(r"\b"+name+r"\b",sentence,re.IGNORECASE) for name in (a,b))
                prompt += (" " if prompt else "") + sentence
                ends.append(len(prompt.encode()))
                wire.append([op,dict(zip(ROLES[op],(a,b),strict=True))])
            prompt += "\nAnswer:" if lang=="en" else "\nВідповідь:"
            ident="ca-"+digest(prompt.encode())[:24]
            bank.append(dict(id=ident,world_id=key_id,language=lang,subject="logic",split=side,
                             source_formal_id=raw["id"],surface_family=f"{lang}/{family}",prompt=prompt,
                             statement_ends=ends[:-1],question_end=ends[-1],statements=wire[:-1],question=wire[-1],
                             answer=answer,formal=raw["formal"],topology=raw["topology"],
                             evidence=raw["evidence"],direction=raw["direction"],cycle_length=raw["cycle_length"]))
    return bank


def balanced_group(world, ordinal, parse, truth):
    # Preserve both byte-matched topology contrasts for seeded and branch
    # conditions, adding one rotated off-person instance to balance labels.
    slot=list(product(("ring","cut"),("forward","backward")))[ordinal%4]
    selected=[r for r in world if r["evidence"]!="off_person" or (r["topology"],r["direction"])==slot]
    assert len(selected)==9
    # Four different queries over identical premises rule out a reader which
    # classifies the world without reading its question. Keep one existing
    # known query and add one entailed, one refuted and one open query.
    base=next(r for r in selected if (r["topology"],r["direction"],r["evidence"])==
              ("ring","forward","branch"))
    statements,(who,target),_=parse(base["formal"])
    facts={(person,status) for op,person,status in statements if op=="r_fact"}
    candidates=sorted({a for _,a,b in statements if a!=who}|
                      {b for _,a,b in statements})
    old_questions={parse(r["formal"])[1][1] for r in selected if parse(r["formal"])[0]==statements}
    proven=next(q for q in candidates if q not in old_questions and (who,q) not in facts and truth(statements,(who,q))=="true")
    denied=next(q for q in candidates if truth(statements,(who,q))=="false")
    unplaced=next(q for q in ("plum","wheat","rye","clay") if q not in candidates)
    base_sentences=base["formal"].rsplit("; ",1)[0]
    for query,label in ((proven,"true"),(denied,"false"),(unplaced,"unknown")):
        assert truth(statements,(who,query))==label
        selected.append(dict(base,id=base["id"]+"/query/"+query,evidence="query_switch",
                             formal=f"{base_sentences}; q_logic({who},{query}) => {label}.",answer=label))
    assert Counter(r["answer"] for r in selected)=={"true":4,"false":4,"unknown":4}
    return selected


def audit_pairs(rows):
    counts=Counter()
    grouped=defaultdict(dict)
    for row in rows:
        g=grouped[row["world_id"],row["language"]]
        if row["evidence"]=="query_switch":
            g["query_switch",row["question"][1]["trait"]]=row
        else:
            g[row["topology"],row["direction"],row["evidence"]]=row
    for group in grouped.values():
        assert len(group)==12
        base=group["ring","forward","branch"]
        queries=[base,*[r for key,r in group.items() if key[0]=="query_switch"]]
        assert len(queries)==4 and len({r["question"][1]["trait"] for r in queries})==4
        assert {r["answer"] for r in queries}=={"true","false","unknown"}
        assert len({r["prompt"].encode()[:r["statement_ends"][-1]] for r in queries})==1
        counts["query_switch_groups"]+=1
        for direction,condition in product(("forward","backward"),("seeded","branch")):
            ring,cut=(group[s,direction,condition] for s in ("ring","cut"))
            assert ring["question"]==cut["question"]
            edits=[(a,b) for a,b in zip(ring["statements"],cut["statements"],strict=True) if a!=b]
            assert len(edits)==1 and edits[0][0][0]==edits[0][1][0]=="r_if"
            assert edits[0][0][1]["trait"]==edits[0][1][1]["trait"]
            a,b=[r["prompt"].encode() for r in (ring,cut)]
            aa,bb=(list(zip([0,*r["statement_ends"]],r["statement_ends"])) for r in (ring,cut))
            spans=[x!=y for x,y in zip((a[i:j] for i,j in aa),(b[i:j] for i,j in bb),strict=True)]
            assert sum(spans)==1 and a[ring["statement_ends"][-1]:]==b[cut["statement_ends"][-1]:]
            assert (ring["answer"]!=cut["answer"])==(condition=="seeded")
            counts[condition]+=1
        off=next(r for r in group.values() if r["evidence"]=="off_person")
        exact=group[off["topology"],off["direction"],"seeded"]
        assert off["question"]==exact["question"] and off["answer"]=="unknown"
        edits=[(a,b) for a,b in zip(off["statements"],exact["statements"],strict=True) if a!=b]
        assert len(edits)==1 and edits[0][0][0]==edits[0][1][0]
        assert edits[0][0][1]["who"]!=edits[0][1][1]["who"]
        counts["off_person"]+=1
    return dict(counts)


def train(repo, out):
    _,oracle,parse,cyclic=imports(repo)
    srcpath=f"{ROOT481}/data/train/formal.jsonl.gz"
    source=blob(repo,PIN481,srcpath)
    pin=json.loads(blob(repo,PIN481,f"{ROOT481}/data/MANIFEST.json"))
    assert digest(source)==pin["files"]["train/formal.jsonl.gz"]["sha256"]
    groups=defaultdict(list)
    for row in load(source):
        assert row["split"]=="train"
        groups[row["world_id"]].append(row)
    lib=styles()
    data=[]
    for ordinal,group in enumerate(groups.values()):
        assert len(group)==12
        data.extend(render(group,balanced_group(group,ordinal,parse,oracle),"train",ordinal,lib,parse,oracle))
    assert len(data)==4608 and len({r["prompt"] for r in data})==len(data)
    assert all(len(cyclic(parse(r["formal"])[0]))==(r["cycle_length"] if r["topology"]=="ring" else 0) for r in data)
    contrasts=audit_pairs(data)
    out.mkdir()
    payload=encode(data)
    (out/"train.jsonl.gz").write_bytes(payload)
    report=dict(source=dict(commit=PIN481,path=srcpath,sha256=digest(source),formal_rows=2304,
                            reused_formal_rows=9*len(groups),new_query_rows=3*len(groups),source_worlds=len(groups)),
                train=dict(rows=len(data),worlds=len(groups),sha256=digest(payload),pair_checks=contrasts,
                           labels_by_language={f"{lang}/{label}":n for (lang,label),n in
                                               Counter((r["language"],r["answer"]) for r in data).items()}))
    (out/"TRAIN.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("Training worlds",len(groups),"bilingual rows",len(data),"pair checks",contrasts)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    train(args.repo,args.out)
