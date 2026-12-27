"""Exact surface bounds and artificial mathematical counterexamples."""
import gzip,hashlib,json,re,unicodedata
from collections import Counter,defaultdict
from build import ROOT,read,answer
from oracle import extract
from score import score,SETS,MASS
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
def sig(k,fields):
    return json.dumps({f:k["answer"][f] for f in fields},sort_keys=True)
def surface(rows,keys):
    p={x["id"]:x["prompt"] for x in rows};g=defaultdict(list)
    for k in keys:
        if k["known"]:g[tuple(sorted(Counter(re.findall(r"\w+",norm(p[k["id"]]))).items()))].append(k)
    fs={"joint":(*SETS,*MASS),"sets":SETS,"mass":MASS,"front":("front",),"elig":("elig",)}
    return dict(known_n=sum(map(len,g.values())),clusters=len(g),sizes=dict(Counter(map(len,g.values()))),
                word_multiset_exact_ceiling={f:sum(max(Counter(sig(x,v) for x in z).values()) for z in g.values()) for f,v in fs.items()})
def controls(rows,keys,s):
    p={x["id"]:x["prompt"] for x in rows};pred=defaultdict(list);c=Counter()
    for k in keys:
        a,q,w=extract(p[k["id"]],s,k["language"],k["n"],k["m"]);g=k["answer"]
        probs=lambda f:[[str(int(x in g[f]))]*2 for x in "ABCDE"[:k["n"]]]
        modes={"gold":g,"uniform":answer(a,q,[1]*k["m"]),"front_equals_elig":{**g,"front":g["elig"]},
               "robust_as_certain_front":{**g,"front":probs("rf")},"ignore_weights":answer(a,q,None)}
        for m,v in modes.items():pred[m].append(dict(id=k["id"],raw=json.dumps(v)))
        c["rf_diff_pf"]+=g["rf"]!=g["pf"]
        c["cross_nonempty"]+=bool(set(g["rf"])-set(g["pf"])-{"-"})
        c["known_nontrivial_mass"]+=k["known"] and any(x[0] not in ("0","1") for f in MASS for x in g[f])
        c["unknown_mixed"]+=not k["known"] and any(x[0]!=x[1] for f in MASS for x in g[f])
    return {"counts":dict(c),"controls":{m:score(keys,v) for m,v in pred.items()}}
if __name__=="__main__":
    data=[(read(ROOT/f"{s}.jsonl.gz"),read(ROOT/f"{s}.key.ndjson.gz")) for s in ("dev","test")]
    print(json.dumps(dict(kind="synthetic mathematical controls only",overlap=overlap([r["prompt"] for p,k in data for r in p]),surface={s:surface(p,k) for s,(p,k) in zip(("dev","test"),data)},controls={s:controls(p,k,s) for s,(p,k) in zip(("dev","test"),data)}),indent=2,sort_keys=True))
