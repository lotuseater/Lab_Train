"""Pinned lexical audit and fixed synthetic/word-only controls. No LLM."""
from collections import defaultdict,Counter
from pathlib import Path
import gzip,hashlib,json,re,unicodedata
from build import ROOT,rows,load,answer,label
from score import score
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
def norm(x):return " ".join(unicodedata.normalize("NFC",x).casefold().split())
def grams(x):
    w=re.findall(r"\w+",norm(x))
    return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(left,right):
    idx=defaultdict(list);sizes=[];mx=0.;near=0
    for i,x in enumerate(left):
        g=grams(x);sizes.append(len(g))
        for t in g:idx[t].append(i)
    for x in right:
        g=grams(x)
        for i,n in Counter(j for t in g for j in idx.get(t,())).items():
            s=n/(len(g)+sizes[i]-n);mx=max(s,mx);near+=s>=.25
    return dict(left=len(left),right=len(right),word5_jaccard_max=mx,word5_ge_025=near)
def prior():
    prompts=[]
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("prior drift "+p)
        if p.endswith(".gz"):b=gzip.decompress(b)
        for row in b.decode().splitlines():
            r=json.loads(row);q=r.get("prompt",r.get("text"))
            if not isinstance(q,str):raise ValueError(p)
            prompts.append(q)
    return prompts
CASES=("gold","open_all","duty_implies_author","author_implies_repair","exclude_supported","access_from_role","access_from_preference","last_B","copy_majority")
def predict(r,kind):
    a,b,t=r["a"],r["b"],r["target"];lab=r["label"];duty=r["duty"];access=r["access"]
    if kind=="open_all":lab="open"
    if kind=="duty_implies_author":lab="support" if duty else "refute"
    if kind=="author_implies_repair":duty=lab=="support"
    if kind=="exclude_supported":access=access and lab!="support"
    if kind=="access_from_role":access=duty
    if kind=="access_from_preference":access=t==r["attr"]
    if kind=="last_B":lab=label(2,b,t)
    if kind=="copy_majority" and r["copy"] and a<2 and b<2 and a!=b:lab="support" if a==t else "refute"
    return answer(r["language"],lab,duty,access)
def weak(rs):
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
    rs=rows();old=prior();q=[r["prompt"] for r in rs];oldn={norm(x) for x in old}
    stories,_=load();ctx=[s["context"] for s in stories.values()]
    # Predeclared: 4 sign cases × every story/language; role=booking=attr=target=0, no copy.
    samples=[r["prompt"] for r in rs if (r["a"],r["b"]) in ((0,0),(0,1),(1,0),(2,2)) and all(r[k]==0 for k in ("role","booking","attr","target","copy"))]
    p=weak(rs);out={}
    for split in ("dev","test"):
        rr=[r for r in rs if r["split"]==split]
        out[split]={k:score(rr,{r["id"]:predict(r,k) for r in rr}) for k in CASES}
        out[split]["train_word_nb"]=score(rr,p[split])
    return dict(evidence_kind="symbolic_and_weak_lexical_controls_only",source_files=len((ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines())-1,
                prior_rows=len(old),unique_new=len(set(map(norm,q))),prior_exact=sum(norm(x) in oldn for x in q),
                context_overlap=overlap(ctx,old),sample_overlap=overlap(samples,old),
                sample_rule="a,b in (0,0),(0,1),(1,0),(2,2), role/booking/attr/target/copy=0, all stories and languages",
                splits=dict(Counter(r["split"] for r in rs)),controls=out)
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
