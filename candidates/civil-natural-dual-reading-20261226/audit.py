"""Pinned lexical overlap and artificial paired controls. No model."""
import gzip,hashlib,json,re
from collections import Counter,defaultdict
from build import ROOT,SPLITS,read,dumps
from score import norm,score,compare
def grams(s):
    w=re.findall(r"\w+",norm(s));return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(prompts):
    idx=defaultdict(list);sizes=[]
    for i,q in enumerate(prompts):
        g=grams(q);sizes.append(len(g))
        for t in g:idx[t].append(i)
    new={norm(p) for p in prompts}
    n=exact=near=0;mx=0;files=0
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError(p)
        if p.endswith(".gz"):b=gzip.decompress(b)
        files+=1
        for s in b.splitlines():
            r=json.loads(s);q=r.get("prompt",r.get("text"))
            if not isinstance(q,str):raise ValueError(p)
            n+=1;exact+=norm(q) in new
            g=grams(q)
            for i,c in Counter(i for t in g for i in idx.get(t,())).items():
                j=c/(sizes[i]+len(g)-c);mx=max(mx,j);near+=j>=.25
    return dict(files=files,prior_prompts=n,new=len(prompts),new_unique=len(new),exact_pairs=exact,word5_max_jaccard=mx,pairs_ge_025=near)
def predictions(keys,mode):
    idx={(k["group"],k["language"],k["a"],k["b"]):k for k in keys}
    out=[]
    for k in keys:
        g,l,a,b=(k[x] for x in ("group","language","a","b"))
        ai,bi=a,b
        if mode in ("fixed_evidence","fixed_both"):ai=0
        if mode in ("fixed_detail","fixed_both"):bi=0
        if mode=="detail_spillover":bi=b^a
        if mode=="evidence_spillover":ai=a^b
        if mode=="wrong_both":ai,bi=1-a,1-b
        aliases=idx[g,l,ai,bi]["aliases"]
        raw=dumps({f:vals[0] for f,vals in aliases.items()})
        if mode=="invalid":raw="unstructured response"
        out.append(dict(id=k["id"],raw=raw))
    return out
def surface(keys,prompts):
    """Pair-level shallow cue audit, not a learned baseline."""
    p={x["id"]:x["prompt"] for x in prompts}
    idx={(x["group"],x["language"],x["a"],x["b"]):x["id"] for x in keys}
    out={}
    for field in ("evidence","detail"):
        c=Counter(n=0,same_word_multiset=0,same_word_count=0,same_char_count=0)
        for g,l,a,b in idx:
            if (a if field=="evidence" else b):continue
            j=idx[g,l,1-a,b] if field=="evidence" else idx[g,l,a,1-b]
            q,r=p[idx[g,l,a,b]],p[j]
            x,y=Counter(re.findall(r"\w+",norm(q))),Counter(re.findall(r"\w+",norm(r)))
            c["n"]+=1;c["same_word_multiset"]+=x==y;c["same_word_count"]+=sum(x.values())==sum(y.values());c["same_char_count"]+=len(q)==len(r)
        out[field]=c
    return out
def run():
    allprompts=[p["prompt"] for s in SPLITS for p in read(ROOT/f"{s}.jsonl")]
    modes=("gold","fixed_evidence","fixed_detail","fixed_both","detail_spillover","evidence_spillover","wrong_both","invalid")
    o={"kind":"artificial scorer controls; not LLM", "overlap":overlap(allprompts),"splits":{}}
    for s in SPLITS:
        k=read(ROOT/f"{s}.key.ndjson")
        p={m:predictions(k,m) for m in modes}
        o["splits"][s]={"surface":surface(k,read(ROOT/f"{s}.jsonl")),"controls":{m:score(k,pp) for m,pp in p.items()},"paired_gold_to_detail_spillover":compare(k,p["gold"],p["detail_spillover"])}
    return o
if __name__=="__main__":print(json.dumps(run(),ensure_ascii=False,sort_keys=True,indent=2))
