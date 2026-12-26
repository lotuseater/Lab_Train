"""Pinned civil overlap checks, exact controls and train-only superficial baselines."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip,hashlib,json,re,unicodedata
from sklearn.feature_extraction.text import CountVectorizer,TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from build import ROOT,rows,load,COMP,LABELS,possible,label
from inverse_check import inverse
from score import score

def norm(x):return " ".join(unicodedata.normalize("NFC",x).casefold().split())
def words(x):return re.findall(r"\w+",norm(x))
def grams(x):
    w=words(x)
    return set(zip(w,w[1:],w[2:],w[3:],w[4:]))

def overlap(left,right):
    # Invert the smaller, prespecified sample, then stream the prior corpus.
    inv=defaultdict(list);lens=[]
    for i,x in enumerate(left):
        g=grams(x);lens.append(len(g))
        for t in g:inv[t].append(i)
    maxsim=0.;near=0
    for x in right:
        g=grams(x)
        for i,n in Counter(i for t in g for i in inv.get(t,())).items():
            sim=n/(len(g)+lens[i]-n)
            maxsim=max(maxsim,sim);near+=sim>=.25
    return dict(left=len(left),right=len(right),word5_jaccard_max=maxsim,word5_ge_025=near)

def prior():
    out=[];files=0
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        path,h=line.split("\t");b=(ROOT.parent.parent/path).read_bytes()
        assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h,path
        if path.endswith(".gz"):b=gzip.decompress(b)
        for l in b.decode().splitlines():
            r=json.loads(l);p=r.get("prompt",r.get("text"))
            assert isinstance(p,str),path
            out.append(p)
        files+=1
    return out,files

def controls(rs):
    train=[r for r in rs if r["split"]=="train"]
    outs={}
    for lang in ("uk","en"):
        tr=[r for r in train if r["language"]==lang]
        # Fit fixed classifiers once using only train; no dev/test fit or tuning.
        v=CountVectorizer(token_pattern=r"(?u)\b\w+\b");m=MultinomialNB(alpha=1)
        m.fit(v.fit_transform([r["prompt"] for r in tr]),[r["label"] for r in tr])
        cv=TfidfVectorizer(analyzer="char",ngram_range=(3,5),min_df=2, max_features=18000)
        cm=LogisticRegression(C=1,max_iter=300,random_state=26)
        cm.fit(cv.fit_transform([r["prompt"] for r in tr]),[r["label"] for r in tr])
        outs[lang]={}
        for split in ("dev","test"):
            rr=[r for r in rs if r["split"]==split and r["language"]==lang]
            prompts=[r["prompt"] for r in rr]
            preds={"word_nb":m.predict(v.transform(prompts)),
                   "char_lr":cm.predict(cv.transform(prompts)),
                   "train_majority":[Counter(r["label"] for r in tr).most_common(1)[0][0]]*len(rr),
                   "stale_original":[label(possible(COMP[r["current"]],r["other"],r["direct"]),r["target"]) for r in rr],
                   "ignore_second_report":[label(possible(r["current"],"all",r["direct"])|possible(r["current"],"notall",r["direct"]),r["target"]) for r in rr]}
            outs[lang][split]={k:score(rr,{r["id"]:LABELS[lang][p] for r,p in zip(rr,ps)}) for k,ps in preds.items()}
    return outs

def run():
    rs=rows()
    for r in rs:
        assert inverse(r["prompt"])==(r["label"],r["world_mask"],COMP[r["current"]],r["current"],r["other"],r["direct"],r["target"])
    index={(r["group_id"],r["language"],r["current"],r["other"],r["direct"],r["target"]):r for r in rs}
    for (g,l,a,b,c,t),r in index.items():
        twin=index[g,l,COMP[a],b,c,t]
        assert Counter(words(r["prompt"]))==Counter(words(twin["prompt"]))
        assert len(r["prompt"].encode())==len(twin["prompt"].encode())
    assert overlap(["one two three four five"],["one two three four five"])["word5_jaccard_max"]==1.0
    old,n=prior()
    oldnorm=Counter(map(norm,old));allnorm=[norm(r["prompt"]) for r in rs]
    assert len(set(allnorm))==len(rs)
    sample=[r["prompt"] for r in rs if r["current"] in ("all","notall") and r["other"]=="some" and r["direct"]=="unknown" and r["target"]==0]
    contexts=[s["context"] for s in load()[0].values()]
    subs={s:[r for r in rs if r["split"]==s] for s in ("train","dev","test")}
    return dict(source_files=n,prior_rows=len(old),inverse_checks=len(rs),normalized_new_unique=len(set(allnorm)),
        prior_exact=sum(oldnorm[x] for x in allnorm), prior_sample=overlap(sample,old),prior_context=overlap(contexts,old),
        sample_rule="all/notall, other some, direct unknown, target 0; 64 full prompts",
        split_counts={s:dict(rows=len(rr),groups=len({r["group_id"] for r in rr}),labels=dict(Counter(r["label"] for r in rr)),
                             gold=score(rr,{r["id"]:r["answer"] for r in rr})) for s,rr in subs.items()},
        paired_word_multiset_and_byte_length_checks=len(rs)//2,baselines=controls(rs))
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
