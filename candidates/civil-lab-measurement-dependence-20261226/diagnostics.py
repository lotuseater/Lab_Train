"""Local synthetic controls and checked lexical overlap; no actual model outcomes."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
import gzip,hashlib,json,re,unicodedata
from build import ROOT,rows,load,R,reference,likelihood,answer
from score import evaluate,parse
def normal(x):return " ".join(unicodedata.normalize("NFC",x).casefold().split())
def prior():
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("prior drift "+p)
        if p.endswith(".gz"):b=gzip.decompress(b)
        for r in map(json.loads,b.decode().splitlines()):
            q=r.get("prompt",r.get("text"))
            if not isinstance(q,str):raise ValueError("not prompt "+p)
            yield q
def grams(x):
    w=re.findall(r"\w+",normal(x));return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(samples,old):
    ix=defaultdict(list);lens=[];near=0;mx=0
    for i,p in enumerate(samples):
        s=grams(p);lens.append(len(s))
        for g in s:ix[g].append(i)
    for p in old:
        g=grams(p)
        for i,n in Counter(i for k in g for i in ix.get(k,())).items():
            j=n/(len(g)+lens[i]-n);near+=j>=.25;mx=max(mx,j)
    return dict(samples=len(samples),prior=len(old),max_word5_jaccard=mx,pairs_ge_025=near)
CASES=("gold","dedup_but_iid","copy_as_independent","shared_as_one","wrong_reliability","missing_as_negative","ignore_c","constant_half")
def predict(x,kind):
    a,b,c,sh,swap,copy=[x[i] for i in ("a","b","c","shared","swap","copy")]
    r,s=R[swap],R[1-swap];n,k,q=parse(x["answer"])
    signs=(a,b,c)
    if kind=="dedup_but_iid":k=n;q=reference(signs,False,r,s)[0]
    if kind=="copy_as_independent" and copy>=0:
        t=(a,b)[copy];p=likelihood(signs,sh,r,s,1)*(r if t==1 else 1-r);m=likelihood(signs,sh,r,s,0)*(r if t==0 else 1-r)
        q=p/(p+m);n+=1;k+=1
    if kind=="shared_as_one" and sh:
        # Mistaken hard collapse: preserve one sign if equal, otherwise discard pair.
        p=m=Q(1);n-=1
        if a==b:p*=r if a else 1-r;m*=r if not a else 1-r
        if c is not None:p*=s if c else 1-s;m*=s if not c else 1-s
        q=p/(p+m)
    if kind=="wrong_reliability":q=reference(signs,sh,s,r)[0]
    if kind=="missing_as_negative" and c is None:n+=1;k+=1;q=reference((a,b,0),sh,r,s)[0]
    if kind=="ignore_c" and c is not None:n-=1;k-=1;q=reference((a,b,None),sh,r,s)[0]
    if kind=="constant_half":q=Q(1,2)
    return answer(n,k,q)
def weak(rs):
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.naive_bayes import MultinomialNB
    out={s:{} for s in ("dev","test")}
    for lang in ("en","uk"):
        train=[r for r in rs if r["split"]=="train" and r["language"]==lang]
        v=CountVectorizer();x=v.fit_transform([r["prompt"] for r in train])
        fits=[MultinomialNB().fit(x,[r["answer"].split()[j] for r in train]) for j in range(3)]
        for s in out:
            rr=[r for r in rs if r["split"]==s and r["language"]==lang];xx=v.transform([r["prompt"] for r in rr])
            vals=zip(*(f.predict(xx) for f in fits))
            out[s].update({r["id"]:" ".join(w) for r,w in zip(rr,vals)})
    return out
def run():
    rs=rows();old=list(prior());oldnorm={normal(p) for p in old};st,_=load()
    # predeclared fixed sample: all story-language groups x four A/B sign patterns,
    # C unobserved, independent, no copy, first accuracy 3/4.
    sample=[r["prompt"] for r in rs if r["c"] is None and not r["shared"] and r["swap"]==0 and r["copy"]==-1]
    p=weak(rs);out={}
    for s in ("dev","test"):
        rr=[r for r in rs if r["split"]==s]
        out[s]={k:evaluate(rr,{r["id"]:predict(r,k) for r in rr}) for k in CASES}
        out[s]["train_word_nb"]=evaluate(rr,p[s])
    return dict(evidence_kind="synthetic_symbolic_and_train_only_lexical_controls",splits=dict(Counter(r["split"] for r in rs)),source_files=len((ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines())-1,
                prior_rows=len(old),unique_normalized=len({normal(r["prompt"]) for r in rs}),prior_exact=sum(normal(r["prompt"]) in oldnorm for r in rs),
                sample_rule="all story-language groups and A/B sign patterns, C unobserved, independent, no copy, first accuracy 3/4",
                context_overlap=overlap([v["context"] for v in st.values()],old),sample_overlap=overlap(sample,old),controls=out)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
