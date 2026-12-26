"""Pinned overlap, held wording baseline and deliberately artificial fault controls."""
import gzip,hashlib,json,re,unicodedata
from collections import Counter,defaultdict
from build import ROOT,read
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
def controls(k):
    out={}
    for mode in ("gold","right_status_relay_trace","stale_first","drop_second","final_wrong"):
        pred=[]
        for x in k:
            a=json.loads(json.dumps(x["answer"]))
            if mode=="right_status_relay_trace":a["p1"]=[x["sources"][3]]
            if mode=="stale_first" and x["sources"][0] not in a["p1"]:a["p1"].append(x["sources"][0])
            if mode=="drop_second":a["p2"]=[]
            if mode=="final_wrong":a["status"]={"S":"U","U":"R","R":"C","C":"S"}[a["status"]]
            pred.append(dict(id=x["id"],raw=json.dumps(a)))
        out[mode]=score(k,pred)["total"]
    return out
def baseline(dev,test):
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    def xy(s):
        rows,keys=s;d={k["id"]:k["answer"]["status"] for k in keys}
        return [r["prompt"] for r in rows],[d[r["id"]] for r in rows]
    x,y=xy(dev);t,z=xy(test)
    base=max(Counter(y),key=Counter(y).get)
    out={"n":len(z),"majority_correct":sum(a==base for a in z)}
    for analyzer,ngram in (("word",(1,1)),("char",(3,5))):
        clf=make_pipeline(CountVectorizer(analyzer=analyzer,ngram_range=ngram,min_df=2),LogisticRegression(max_iter=1000,random_state=0))
        clf.fit(x,y);pred=clf.predict(t);out[analyzer+"_correct"]=int(sum(pred==z))
    return out
if __name__=="__main__":
    data=[(read(ROOT/f"{s}.jsonl.gz"),read(ROOT/f"{s}.key.ndjson")) for s in ("dev","test")]
    print(json.dumps({"overlap":overlap([x["prompt"] for p,k in data for x in p]),"controls":{s:controls(k) for s,(p,k) in zip(("dev","test"),data)},"surface_diagnostic":baseline(*data)},indent=2,sort_keys=True))
