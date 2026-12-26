"""Finite, non-extracting diagnostic for plain-vs-object answer formatting."""
import json,unicodedata
from collections import Counter,defaultdict
from build import ROOT,SPLITS,MODES,LANGS,read
def norm(x):return " ".join(unicodedata.normalize("NFC",x).casefold().replace("’","'").replace("ʼ","'").split())
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate")
        d[k]=v
    return d
def classify(k,raw):
    """Recognize only the whole response, never an answer substring."""
    gold={norm(x) for x in k["aliases"]};foil={norm(x) for x in k["foil"]};other={norm(x) for x in k["other"]}
    if gold&foil or gold&other or foil&other:raise ValueError("ambiguous aliases")
    known=gold|foil|other
    def value(s):
        q=norm(s)
        return "correct" if q in gold else "wrong" if q in foil|other else "unrecognized"
    if not isinstance(raw,str):return dict(observed="unresolved",content="unrecognized",strict=False,alternate_correct=False)
    s=raw.strip()
    # No substring extraction, no markdown/labels, no punctuation stripping.
    if "\n" not in s and "\r" not in s and norm(s) in known:
        observed,content="plain",value(s)
    else:
        try:
            p=json.loads(s,object_pairs_hook=unique)
            if not isinstance(p,dict) or set(p)!={"answer"} or not isinstance(p["answer"],str) or not norm(p["answer"]):raise ValueError("schema")
            observed,content="object",value(p["answer"])
        except (ValueError,TypeError,RecursionError):
            observed,content="unresolved","unrecognized"
    return dict(observed=observed,content=content,strict=observed==k["mode"] and content=="correct",alternate_correct=observed in MODES and observed!=k["mode"] and content=="correct")
def flags(keys,predictions):
    ids={k["id"] for k in keys}
    if len(ids)!=len(keys) or len({k["split"] for k in keys})!=1:raise ValueError("invalid key set")
    p={}
    for r in predictions:
        if set(r)!={"id","raw"} or r["id"] in p:raise ValueError("prediction schema/duplicate")
        p[r["id"]]=r["raw"]
    if set(p)!=ids:raise ValueError("prediction coverage")
    return {k["id"]:classify(k,p[k["id"]]) for k in keys}
def cell(x,y):return ("both_correct","left_only","right_only","both_wrong")[(0 if x else 2)+(0 if y else 1)]
def score(keys,predictions):
    f=flags(keys,predictions)
    idx={(k["group"],k["language"],k["world"],k["mode"]):k["id"] for k in keys}
    if len(idx)!=len(keys):raise ValueError("duplicate coordinates")
    def counts(rows):
        c=Counter(n=0,strict=0,recognized_correct=0,recognized_wrong=0,unrecognized=0,alternate_correct=0,object_unrecognized=0,unresolved=0,requested_recognized=0)
        for k in rows:
            x=f[k["id"]];c["n"]+=1;c["strict"]+=x["strict"];c["recognized_correct"]+=x["content"]=="correct";c["recognized_wrong"]+=x["content"]=="wrong";c["unrecognized"]+=x["content"]=="unrecognized";c["alternate_correct"]+=x["alternate_correct"];c["object_unrecognized"]+=x["observed"]=="object" and x["content"]=="unrecognized";c["unresolved"]+=x["observed"]=="unresolved";c["requested_recognized"]+=x["observed"]==k["mode"] and x["content"]!="unrecognized"
        return c
    groups=sorted({k["group"] for k in keys})
    pair={a:{kind:Counter(both_correct=0,left_only=0,right_only=0,both_wrong=0) for kind in ("strict","recognized")} for a in ("format_plain_vs_object","world_0_vs_1","language_uk_vs_en")}
    family={g:{a:{kind:Counter() for kind in ("strict","recognized")} for a in pair} for g in groups}
    for (g,l,w,m),i in idx.items():
        for axis,include,j in (("format_plain_vs_object",m=="plain",idx[g,l,w,"object"]),("world_0_vs_1",w==0,idx[g,l,1-w,m]),("language_uk_vs_en",l=="uk",idx[g,"en",w,m])):
            if not include:continue
            for kind in ("strict","recognized"):
                x,y=(f[z]["strict"] if kind=="strict" else f[z]["content"]=="correct" for z in (i,j));c=cell(x,y);pair[axis][kind][c]+=1;family[g][axis][kind][c]+=1
    return dict(overall=counts(keys),by_mode={m:counts([k for k in keys if k["mode"]==m]) for m in MODES},by_language={l:counts([k for k in keys if k["language"]==l]) for l in LANGS},by_family={g:counts([k for k in keys if k["group"]==g]) for g in groups},pairs=pair,pairs_by_family=family,exact_families={kind:sum(all(f[k["id"]]["strict"] if kind=="strict" else f[k["id"]]["content"]=="correct" for k in keys if k["group"]==g) for g in groups) for kind in ("strict","recognized")},families=len(groups))
def compare(keys,baseline,candidate):
    a=score(keys,baseline);b=score(keys,candidate);x=flags(keys,baseline);y=flags(keys,candidate)
    cells={"both_correct":0,"repair":0,"loss":0,"both_wrong":0}
    g={g:{k:cells.copy() for k in ("strict","recognized")} for g in a["by_family"]};t={k:cells.copy() for k in ("strict","recognized")}
    for k in keys:
        i=k["id"]
        for kind in t:
            old,new=(z[i]["strict"] if kind=="strict" else z[i]["content"]=="correct" for z in (x,y))
            c=cell(old,new).replace("left_only","loss").replace("right_only","repair")
            t[kind][c]+=1;g[k["group"]][kind][c]+=1
    return dict(baseline=a,candidate=b,transitions=t,by_family=g,families_with_loss={k:sum(v[k]["loss"]>0 for v in g.values()) for k in t})
if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("split",choices=SPLITS);ap.add_argument("predictions");ap.add_argument("--baseline");args=ap.parse_args()
    k=read(ROOT/f"{args.split}.key.ndjson");p=read(args.predictions);out=compare(k,read(args.baseline),p) if args.baseline else score(k,p)
    print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
