"""Exact surface bounds and artificial mathematical counterexamples."""
import gzip,hashlib,json,re,unicodedata
from collections import Counter,defaultdict
from build import ROOT,read,OPTIONS
from oracle import extract
from score import score,FIELDS,SETS
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def grams(s):
    w=re.findall(r"\w+",norm(s));return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(prompts):
    idx=defaultdict(list);sizes=[]
    for i,q in enumerate(prompts):
        g=grams(q);sizes.append(len(g))
        for t in g:idx[t].append(i)
    new={norm(p) for p in prompts};n=exact=near=files=0;mx=0
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError(p)
        if p.endswith(".gz"):b=gzip.decompress(b)
        files+=1
        for line in b.splitlines():
            r=json.loads(line);q=r.get("prompt",r.get("text"))
            if not isinstance(q,str):raise ValueError(p)
            n+=1;exact+=norm(q) in new;g=grams(q)
            for i,c in Counter(i for t in g for i in idx.get(t,())).items():
                j=c/(sizes[i]+len(g)-c);mx=max(mx,j);near+=j>=.25
    return dict(files=files,prior_prompts=n,new=len(prompts),new_unique=len(new),exact=exact,word5_max_jaccard=mx,pairs_ge_025=near)
def signature(k,f):
    a=k["answer"]
    return json.dumps(a if f=="joint" else {v:a[v] for v in SETS} if f=="sets" else a[f],sort_keys=True)
def surface(rows,keys):
    p={x["id"]:x["prompt"] for x in rows};g=defaultdict(list)
    for k in keys:g[tuple(sorted(Counter(re.findall(r"\w+",norm(p[k["id"]]))).items()))].append(k)
    fs=("live",*FIELDS,"sets","joint")
    ceiling={f:sum(max(Counter(signature(x,f) for x in v).values()) for v in g.values()) for f in fs}
    idx={(k["group"],k["language"],k["pattern"],tuple(k["axis"])):k for k in keys}
    ds=[(x,idx[g,l,n,(1,2)]) for (g,l,n,s),x in idx.items() if s==(0,3)]
    return dict(n=len(keys),word_multiset_clusters=len(g),cluster_sizes=dict(Counter(len(v) for v in g.values())),
                exact_bow_ceiling=ceiling,diagonal_pairs=dict(n=len(ds),**{f:sum(signature(a,f)!=signature(b,f) for a,b in ds) for f in fs}))
def setstr(x):return "".join(sorted(x)) or "-"
def members(x):return set(x)-{"-"}
def controls(rows,keys,split):
    p={x["id"]:x["prompt"] for x in rows};pred=defaultdict(list);counts=Counter()
    for k in keys:
        _,a,q,live=extract(p[k["id"]],k["language"],split);g=k["answer"]
        gu=members(g["g"]);pf=members(g["pf"]);rf=members(g["rf"])
        def replace_rf(r,d=None):
            return {**g,"rf":setstr(r),"cross":setstr(r-pf),"localonly":setstr(pf-r),**({"dom":sorted(d)} if d is not None else {})}
        strict=[]
        for h in live:
            strict.append({x+">"+y for x in gu for y in gu if x!=y and all(u>=v for u,v in zip(q[OPTIONS.index(x)][h],q[OPTIONS.index(y)][h])) and any(u>v for u,v in zip(q[OPTIONS.index(x)][h],q[OPTIONS.index(y)][h]))})
        def from_dom(d):return replace_rf(gu-{v[-1] for v in d},d)
        modes={"gold":g,"robust_equals_possible":replace_rf(pf),
               "intersection_local_strict":from_dom(set.intersection(*strict)),
               "union_local_strict":from_dom(set.union(*strict)),
               "robust_equals_necessary":replace_rf(members(g["nf"])),
               "robust_drop_cross":replace_rf(rf&pf)}
        for m,v in modes.items():pred[m].append(dict(id=k["id"],raw=json.dumps(v)))
        counts["rf_diff_pf"]+=rf!=pf
        counts["cross_nonempty"]+=bool(rf-pf)
        counts["localonly_nonempty"]+=bool(pf-rf)
        counts["both_nonempty"]+=bool(rf-pf) and bool(pf-rf)
        counts["empty_nf_nonempty_rf"]+=g["nf"]=="-" and bool(rf)
        counts["guaranteed_empty"]+=not gu
        counts["strict_intersection_diff"]+=set(g["dom"])!=set.intersection(*strict)
    return {"counters":dict(counts),"predictions":{m:score(keys,v)["all"] for m,v in pred.items()}}
if __name__=="__main__":
    data=[(read(ROOT/f"{s}.jsonl.gz"),read(ROOT/f"{s}.key.ndjson.gz")) for s in ("dev","test")]
    print(json.dumps(dict(kind="deterministic synthetic; no learned predictions",overlap=overlap([r["prompt"] for p,k in data for r in p]),surface={s:surface(p,k) for s,(p,k) in zip(("dev","test"),data)},controls={s:controls(p,k,s) for s,(p,k) in zip(("dev","test"),data)},labels={s:{f:dict(Counter(k["answer"][f] for k in ks)) for f in SETS} for s,(_,ks) in zip(("dev","test"),data)}),indent=2,sort_keys=True))
