"""Pinned lexical overlap, surface baseline, explicit artificial policy failures."""
import gzip,hashlib,json,re,unicodedata
from collections import Counter,defaultdict
from build import ROOT,read,label,G
from oracle import extract
from score import score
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
def sum_front(ab,options):
    scores={x:sum(ab["AB".index(x)][1]) for x in options}
    return "".join(x for x in "AB" if x in scores and scores[x]==max(scores.values())) if scores else "-"
def controls(rows,keys,split):
    p={r["id"]:r["prompt"] for r in rows};pred=defaultdict(list)
    for k in keys:
        ab=extract(p[k["id"]],k["language"],split);a=k["answer"]
        options=[x for x in "AB" if a[x.lower()]=="G"]
        modes={
          "gold":a,
          "sum_unconstrained":{**a,"frontier":sum_front(ab,"AB")},
          "sum_after_guarantee":{**a,"frontier":sum_front(ab,options)},
          "equality_only":label(tuple((tuple(int(bits[2*j]==bits[2*j+1]) for j in range(2) for _ in range(2)),u) for bits,u in ab)),
          "sometimes_as_guaranteed":label(tuple((G if any(all(bits[2*j:2*j+2]) for j in range(2)) else bits,u) for bits,u in ab)),
          "marginals_not_joint":label(tuple((bits,tuple(sorted(u[person::2])[s] for s in range(2) for person in range(2))) for bits,u in ab))
        }
        for m,v in modes.items():pred[m].append(dict(id=k["id"],raw=json.dumps(v)))
    return {m:score(keys,v)["all"] for m,v in pred.items()}
def coupling_pairs(rows,keys):
    r={x["id"]:x["prompt"] for x in rows}
    maps={(k["group"],k["language"],*axis):k for k in keys for axis in k["axes"]}
    pairs=set()
    for (g,l,n,p,o),k in maps.items():
        if n==0:pairs.add((k["id"],maps[g,l,1,p,o]["id"]))
    kmap={k["id"]:k["answer"] for k in keys}
    return dict(unique_pairs=len(pairs),same_word_multiset=sum(Counter(re.findall(r"\w+",norm(r[a])))==Counter(re.findall(r"\w+",norm(r[b]))) for a,b in pairs),
                changed_relation=sum(kmap[a]["r"]!=kmap[b]["r"] for a,b in pairs),
                changed_frontier=sum(kmap[a]["frontier"]!=kmap[b]["frontier"] for a,b in pairs))
def baseline(dev,test):
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    def xy(data,field):
        r,k=data;d={x["id"]:x["answer"][field] for x in k}
        return [x["prompt"] for x in r],[d[x["id"]] for x in r]
    out={}
    for f in ("a","b","r","frontier"):
        x,y=xy(dev,f);t,z=xy(test,f)
        base=sorted(Counter(y).items(),key=lambda x:(-x[1],x[0]))[0][0]
        q={"n":len(z),"majority_correct":sum(a==base for a in z)}
        for analyzer,ngram in (("word",(1,1)),("char",(3,5))):
            clf=make_pipeline(CountVectorizer(analyzer=analyzer,ngram_range=ngram,min_df=2),LogisticRegression(max_iter=1000,random_state=0))
            clf.fit(x,y);pred=clf.predict(t);q[analyzer+"_correct"]=int(sum(pred==z))
        out[f]=q
    return out
if __name__=="__main__":
    data=[(read(ROOT/f"{s}.jsonl.gz"),read(ROOT/f"{s}.key.ndjson")) for s in ("dev","test")]
    print(json.dumps(dict(kind="deterministic synthetic, no model",overlap=overlap([x["prompt"] for p,k in data for x in p]),controls={s:controls(p,k,s) for s,(p,k) in zip(("dev","test"),data)},labels={s:{f:dict(Counter(k["answer"][f] for k in ks)) for f in ("a","b","r","frontier")} for s,(_,ks) in zip(("dev","test"),data)},surface=baseline(*data),coupled_pairs={s:coupling_pairs(p,k) for s,(p,k) in zip(("dev","test"),data)}),indent=2,sort_keys=True))
