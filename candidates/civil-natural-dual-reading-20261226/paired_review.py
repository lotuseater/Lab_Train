"""Add Sol's BOARD 4675 diagnostics without altering #216 keys or scorer."""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,json
from build import ROOT,read
from score import norm,parse,pairs,score,compare,FIELDS
AXES=(*FIELDS,"joint")
LABELS=("Y","N","U")
OUTCOMES=(*LABELS,"OTHER","INVALID")
# Diagnostic classes only: never expand the original correctness aliases.
WORDS={
    "uk":{"Y":("так",),"N":("ні",),"U":("невідомо","не відомо","не встановлено")},
    "en":{"Y":("yes",),"N":("no",),"U":("unknown","not established")},
}
# Predeclared semantics from the frozen questions, not inferred from predictions.
CHOICES={"d05":("Y","U"),"t05":("N","U")}
ACCESS={"d06":("Y","N"),"t06":("Y","N")}
def verify_sources(root=ROOT):
    records={}
    for line in (root/"REVIEW-SOURCES.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        name,sha=line.split("\t")
        if Path(name).name!=name or name in records:raise ValueError("source manifest")
        b=(root/name).read_bytes()
        got=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
        if got!=sha:raise ValueError("frozen source drift: "+name)
        records[name]=got
    expected={"README.md","OVERLAP-SOURCES.tsv","DIAGNOSTICS.json","audit.py","build.py","score.py","stories.py","test_build.py","dev.jsonl","test.jsonl","dev.key.ndjson","test.key.ndjson"}
    if records.keys()!=expected:raise ValueError("source set")
    return records
def keys_for(split,root=ROOT):
    if split not in ("dev","test"):raise ValueError("split")
    pins=verify_sources(root)
    keys=read(root/f"{split}.key.ndjson");prompts=read(root/f"{split}.jsonl")
    if len(keys)!=48 or len(prompts)!=48 or {k["id"] for k in keys}!={p["id"] for p in prompts}:raise ValueError("frozen IDs")
    if len({k["id"] for k in keys})!=48 or any(k["split"]!=split for k in keys):raise ValueError("keys")
    groups=defaultdict(set)
    for k in keys:
        coord=(k["language"],k["a"],k["b"])
        if coord in groups[k["group"]]:raise ValueError("duplicate coordinate")
        groups[k["group"]].add(coord)
    expected={(l,a,b) for l in ("uk","en") for a in (0,1) for b in (0,1)}
    if len(groups)!=6 or any(v!=expected for v in groups.values()):raise ValueError("incomplete family")
    return keys,pins
def blank(names):
    return dict.fromkeys(names,0)
def four(x,y,cells):
    return cells[(0 if x else 2)+(0 if y else 1)]
BILINGUAL=("both_correct","only_uk","only_en","both_wrong")
WITHIN=("both_correct","evidence_only","detail_only","both_wrong")
TRANSITION=("both_correct","loss","repair","both_wrong")
def flags(keys,predictions):
    # Original exact receipt validation and original unchanged metrics.
    original=score(keys,predictions)
    raw={r["id"]:parse(r["raw"]) for r in predictions}
    result={}
    for k in keys:
        i=k["id"];p=raw[i];g=pairs(k)
        f={x:p is not None and p[x] in g[x] for x in FIELDS}
        f["joint"]=all(f.values());result[i]=f
    return original,raw,result
def classified(k,parsed):
    if parsed is None:return "INVALID"
    p=parsed["evidence"]
    for cls,aliases in WORDS[k["language"]].items():
        if p in {norm(a) for a in aliases}:return cls
    return "OTHER"
def classes(keys,raw,mapping,kind):
    sel=[k for k in keys if k["group"] in mapping]
    if len(sel)!=8:raise ValueError("expected one eight-row scoped family")
    table={y:blank(OUTCOMES) for y in LABELS}
    bylang={l:{y:blank(OUTCOMES) for y in LABELS} for l in ("uk","en")}
    for k in sel:
        gold=mapping[k["group"]][k["a"]]
        if set(map(norm,k["aliases"]["evidence"]))!=set(map(norm,WORDS[k["language"]][gold])):
            raise ValueError("diagnostic class/key disagreement")
        pred=classified(k,raw[k["id"]])
        table[gold][pred]+=1;bylang[k["language"]][gold][pred]+=1
    result={"n":len(sel),"family":sel[0]["group"],"matrix_gold_by_predicted":table,"by_language":bylang,
        "gold_support":{y:sum(row.values()) for y,row in table.items()},
        "invalid":sum(row["INVALID"] for row in table.values()),"unrecognized":sum(row["OTHER"] for row in table.values())}
    if kind=="consent":
        result["diagnostic_errors"]={
            "unsupported_affirmation":table["N"]["Y"]+table["U"]["Y"],
            "explicit_refusal_as_affirmation":table["N"]["Y"],
            "unanswered_as_affirmation":table["U"]["Y"],
            "unanswered_as_refusal":table["U"]["N"],
            "affirmation_as_refusal":table["Y"]["N"],
            "known_as_unknown":table["Y"]["U"]+table["N"]["U"],
            "justified_unknown":table["U"]["U"],
        }
    else:
        result["diagnostic_errors"]={"wrong_compatible":table["N"]["Y"],"wrong_incompatible":table["Y"]["N"],
            "known_as_unknown":table["Y"]["U"]+table["N"]["U"]}
    return result
def extended(keys,predictions):
    original,raw,ok=flags(keys,predictions)
    idx={(k["group"],k["language"],k["a"],k["b"]):k["id"] for k in keys}
    families=sorted({k["group"] for k in keys})
    globalbil={x:blank(BILINGUAL) for x in AXES};globalwithin=blank(WITHIN)
    gp={g:{"n":8,"bilingual":{x:blank(BILINGUAL) for x in AXES},
        "within":blank(WITHIN),"within_by_language":{l:blank(WITHIN) for l in ("uk","en")}} for g in families}
    for (g,l,a,b),i in idx.items():
        f=ok[i];c=four(f["evidence"],f["detail"],WITHIN)
        gp[g]["within"][c]+=1;gp[g]["within_by_language"][l][c]+=1;globalwithin[c]+=1
        if l=="uk":
            other=ok[idx[g,"en",a,b]]
            for x in AXES:
                cell=four(f[x],other[x],BILINGUAL)
                gp[g]["bilingual"][x][cell]+=1;globalbil[x][cell]+=1
    return {"original":original,"bilingual_correctness":globalbil,"within_row":globalwithin,"by_family":gp,
        "consent":classes(keys,raw,CHOICES,"consent"),"equal_access_rule":classes(keys,raw,ACCESS,"access"),
        "n_families":len(families),"n_language_pairs":len(idx)//2}
def paired_extended(keys,baseline,candidate):
    a=extended(keys,baseline);b=extended(keys,candidate)
    _,_,x=flags(keys,baseline);_,_,y=flags(keys,candidate)
    gp={g:{f:blank(TRANSITION) for f in AXES} for g in a["by_family"]}
    lang={l:{f:blank(TRANSITION) for f in AXES} for l in ("uk","en")}
    allcells={f:blank(TRANSITION) for f in AXES}
    for k in keys:
        i=k["id"]
        for f in AXES:
            c=four(x[i][f],y[i][f],TRANSITION)
            gp[k["group"]][f][c]+=1;lang[k["language"]][f][c]+=1;allcells[f][c]+=1
    return {"baseline":a,"candidate":b,"original_paired":compare(keys,baseline,candidate),
        "transitions":allcells,"transitions_by_family":gp,"transitions_by_language":lang,
        "families_with_at_least_one_loss":{f:sum(g[f]["loss"]>0 for g in gp.values()) for f in AXES},
        "families_with_at_least_one_repair":{f:sum(g[f]["repair"]>0 for g in gp.values()) for f in AXES}}
def evaluate(split,predictions,baseline=None):
    keys,pins=keys_for(split)
    report=extended(keys,predictions) if baseline is None else paired_extended(keys,baseline,predictions)
    return {"schema":"civil-natural-dual-review-v1","split":split,"source_git_blobs":pins,"report":report}
if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("split",choices=("dev","test"));ap.add_argument("predictions");ap.add_argument("--baseline")
    args=ap.parse_args();r=evaluate(args.split,read(args.predictions),read(args.baseline) if args.baseline else None)
    print(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2))
