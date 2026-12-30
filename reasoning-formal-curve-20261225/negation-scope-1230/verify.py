"""Independent rendered-premise Boolean oracle and split/pair audit."""
import argparse, hashlib, json, re
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from build import FORMS, OPS

def parse(text, lang):
    facts=[];rules=[]
    for sentence in text.split(". ") if not text.endswith(".") else text[:-1].split(". "):
        if lang=="en":
            r=re.fullmatch(r"Every object with tag (\w+) has tag (\w+)",sentence)
            f=re.fullmatch(r"(\w+) (has|lacks) tag (\w+)",sentence)
            sign="has"
        else:
            r=re.fullmatch(r"Кожен об’єкт із міткою «(\w+)» має мітку «(\w+)»",sentence)
            f=re.fullmatch(r"Об’єкт (\w+) (має|не має) мітку «(\w+)»",sentence)
            sign="має"
        if r: rules.append(r.groups())
        elif f: facts.append((f[1],f[3],f[2]==sign))
        else: raise AssertionError(sentence)
    return facts,rules

def compatible_models(facts,rules,target):
    names={p for p,_,_ in facts}
    assert target in names
    tags=sorted({t for _,t,_ in facts}|{t for r in rules for t in r})
    models={}
    for who in names:
        rows=[]
        for bits in product((False,True),repeat=len(tags)):
            values=dict(zip(tags,bits))
            if any(values[t]!=s for p,t,s in facts if p==who):continue
            if any(values[x] and not values[y] for x,y in rules):continue
            rows.append(values)
        assert rows, ("inconsistent",who)
        models[who]=rows
    return models[target]

def eval_op(op,x,y):
    # Explicit classical evaluation, separate from build's min/max rules.
    if op=="and": return x and y
    if op=="not_and": return not(x and y)
    if op=="or": return x or y
    if op=="not_or": return not(x or y)
    if op=="neither": return (not x) and (not y)
    if op=="not_a_or_not_b": return (not x) or (not y)
    if op=="a_and_not_b": return x and not y
    if op=="not_a_and_b": return (not x) and y
    if op=="not_a_and_b_neg": return not((not x) and y)
    if op=="a_and_not_b_neg": return not(x and (not y))
    raise AssertionError(op)

def verdict(vals):
    v=set(vals)
    assert v
    return "true" if v=={True} else "false" if v=={False} else "unknown"

def lines(p):return [json.loads(l) for l in p.read_text().splitlines()]
def load(data,split):
    if split=="train":
        return [r for p in sorted(data.glob("train-*.jsonl")) for r in lines(p)]
    items=[r for p in sorted(data.glob("held-input-*.jsonl")) for r in lines(p)]
    keys=[r for p in sorted(data.glob("held-key-*.jsonl")) for r in lines(p)]
    mapping={(r["group_id"],r["language"]):r for r in keys}
    assert len(mapping)==len(items)==len(keys)
    for r in items:
        k=mapping[(r["group_id"],r["language"])]
        assert [q["id"] for q in r["queries"]]==[q["id"] for q in k["queries"]]
        yield_record={**k,"prefix":r["prefix"],"queries":[{**q,**v} for q,v in zip(r["queries"],k["queries"])]}
        r.update(yield_record)
    return items

def audit(data):
    manifest=json.loads((data/"MANIFEST.json").read_text())
    assert set(manifest["files"])=={p.name for p in data.glob("*.jsonl")}
    for filename,stats in manifest["files"].items():
        path=data/filename
        assert hashlib.sha256(path.read_bytes()).hexdigest()==stats["sha256"]
        rows=lines(path)
        assert len(rows)==stats["groups"] and sum(len(r["queries"]) for r in rows)==stats["queries"]
    ids=set();prompts=set();names=defaultdict(set);tags=defaultdict(set);report={}
    flip={"true":"false","false":"true","unknown":"unknown"}
    for split in ("train","held"):
        groups=load(data,split); counts=Counter();cells=Counter();worlds=defaultdict(dict);mismatches=Counter()
        for r in groups:
            lang=r["language"];fam=r["family"];wid=r["group_id"]
            assert lang in ("en","uk") and r["split"]==split
            assert fam in ((0,1) if split=="train" else (2,3))
            assert wid not in worlds or lang not in worlds[wid]
            prefix,instruction,empty=r["prefix"].split("\n")
            assert instruction and not empty
            facts,rules=parse(prefix,lang)
            names[split].update(p for p,_,_ in facts)
            tags[split].update(t for _,t,_ in facts)
            tags[split].update(t for q in rules for t in q)
            models=compatible_models(facts,rules,r["target"])
            a,b=r["tags"]
            atomic=[verdict(m[t] for m in models) for t in (a,b)]
            assert atomic==r["atomic"]
            cells[(lang,fam,r["depth"],*atomic)]+=1
            actual={}
            for q in r["queries"]:
                op=q["op"];ident=q["id"]
                want=FORMS[lang][fam][OPS.index(op)].format(n=r["target"],a=a if lang=="en" else f"«{a}»",b=b if lang=="en" else f"«{b}»")
                assert q["question"]==want, ident
                val=verdict(eval_op(op,m[a],m[b]) for m in models)
                assert val==q["answer"], (ident,val,q["answer"])
                prompt=r["prefix"]+q["question"]+"\nAnswer:"
                assert ident not in ids and prompt not in prompts and op not in actual
                ids.add(ident); prompts.add(prompt); actual[op]=val;counts[(lang,op,val)]+=1
            assert set(actual)==set(OPS)
            # Scope contrast and De Morgan equivalences in every evidence group.
            assert actual["not_and"]==actual["not_a_or_not_b"]==flip[actual["and"]]
            assert actual["not_or"]==actual["neither"]==flip[actual["or"]]
            assert actual["not_a_and_b_neg"]==flip[actual["not_a_and_b"]]
            assert actual["a_and_not_b_neg"]==flip[actual["a_and_not_b"]]
            mismatches[lang]+=actual["not_and"]!=actual["neither"]
            worlds[wid][lang]=(atomic,actual,r["family"],r["depth"])
        assert len(groups)==144 and len(worlds)==72
        assert len(cells)==72 and set(cells.values())=={2}
        assert all(v["en"]==v["uk"] for v in worlds.values())
        assert len(counts)==60 # every op and language has all three labels
        report[split]=dict(worlds=len(worlds),contexts=len(groups),prompts=sum(counts.values()),
            cell_count=len(cells),scope_distinguishing={**mismatches},
            label_counts={"/".join(k):v for k,v in sorted(counts.items())})
    assert names["train"].isdisjoint(names["held"])
    assert tags["train"].isdisjoint(tags["held"])
    return {"distinct_prompts":len(prompts),"unique_ids":len(ids),"splits":report,
            "limitations":"Public development; held surface families and lexical pools, not held proof topology; oracle checks rendered premises and reviewed query templates. No runtime/tokenizer/model qualification."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);args=p.parse_args()
    print(json.dumps(audit(args.data),indent=2))
