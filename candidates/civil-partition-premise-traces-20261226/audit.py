"""Local symbolic controls, structural shortcut margin and pinned overlap."""
from collections import Counter,defaultdict
from fractions import Fraction as F
import gzip,hashlib,json,re,unicodedata
from build import *
from score import evaluate
from inverse import inverse
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def grams(s):
    w=re.findall(r"\w+",norm(s));return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def old():
    for l in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=l.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("pin drift")
        if p.endswith(".gz"):b=gzip.decompress(b)
        for x in b.splitlines():
            z=json.loads(x);q=z.get("prompt",z.get("text"))
            if not isinstance(q,str):raise ValueError("schema")
            yield q
def overlap(samples,old):
    idx=defaultdict(list);lens=[];mx=0;near=0
    for i,p in enumerate(samples):
        s=grams(p);lens.append(len(s))
        for t in s:idx[t].append(i)
    for p in old:
        s=grams(p)
        for i,n in Counter(i for t in s for i in idx.get(t,())).items():
            j=n/(len(s)+lens[i]-n);mx=max(mx,j);near+=j>=.25
    return dict(samples=len(samples),prior=len(old),word5_max=mx,ge_025=near)
CASES=("gold","iid","wrong_model_gold_bounds","first_model","uniform_average","wrong_sign_gold_bounds","wrong_accuracy","missing_as_negative","constant_half","copy_as_new","invalid")
def predict(r,k):
    signs=tuple(r["signs"]);ms=MODELS[r["model"]];acc=ACCURACIES[r["reliability"]];g=r["answer"].split()
    if k=="iid":return reference(signs,("A|B|C",),acc)
    if k=="wrong_model_gold_bounds":
        p=reference(signs,("A|B|C",),acc).split();return " ".join((*p[:3],*g[3:]))
    if k=="first_model":return reference(signs,(ms[0],),acc)
    if k=="uniform_average":
        ps=[posterior(signs,p,acc) for p in g[1].split(";")];q=frac(sum(ps)/len(ps));return " ".join((*g[:3],q,q))
    if k=="wrong_sign_gold_bounds":
        p=reference(tuple(None if x is None else 1-x for x in signs),ms,acc).split();return " ".join((*p[:3],*g[3:]))
    if k=="wrong_accuracy":return reference(signs,ms,ACCURACIES[1-r["reliability"]])
    if k=="missing_as_negative":return reference(tuple(0 if x is None else x for x in signs),ms,acc)
    if k=="constant_half":return " ".join((*g[:3],"1/2","1/2"))
    if k=="copy_as_new" and r["copy"]:return " ".join(("D+" if g[0]=="none" else g[0]+",D+",*g[1:]))
    if k=="invalid":return "?"
    return r["answer"]
def modal(train,dev,keys):
    table=defaultdict(Counter)
    for r in train:table[tuple(r[k] for k in keys)][tuple(r["answer"].split()[3:])]+=1
    def pred(r):
        c=table[tuple(r[k] for k in keys)];return min(c,key=lambda p:(-c[p],p))
    return dict(correct=sum(pred(r)==tuple(r["answer"].split()[3:]) for r in dev),rows=len(dev))
def lex(train,dev):
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.naive_bayes import MultinomialNB
    pred={}
    for l in LANGS:
        tr=[r for r in train if r["language"]==l];dv=[r for r in dev if r["language"]==l]
        v=CountVectorizer();x=v.fit_transform([r["prompt"] for r in tr]);z=v.transform([r["prompt"] for r in dv])
        fs=[MultinomialNB().fit(x,[r["answer"].split()[i] for r in tr]) for i in range(5)]
        for r,y in zip(dv,zip(*(m.predict(z) for m in fs))):pred[r["id"]]=" ".join(y)
    return pred
def run():
    rs=[r for s in SPLITS for r in read_split(s)];prev=list(old());pn={norm(x) for x in prev};st,_=load()
    samples=[r["prompt"] for r in rs if tuple(r["signs"]) in ((0,1,None),(1,1,1)) and r["model"] in (0,15) and r["reliability"]==0 and r["copy"]==0]
    train=[r for r in rs if r["split"]=="train"];dev=[r for r in rs if r["split"]=="dev"]
    o=dict(kind="symbolic and train-only weak lexical controls",rows=Counter(r["split"] for r in rs),overlap=dict(prior_files=len((ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines())-1,prior_prompts=len(prev),unique_new=len({norm(r["prompt"]) for r in rs}),exact=sum(norm(r["prompt"]) in pn for r in rs),contexts=overlap([s["context"] for s in st.values()],prev),sample=overlap(samples,prev)),modal_without_signs=modal(train,dev,("model","reliability","copy")),controls={})
    for s in ("dev","test"):
        rr=[r for r in rs if r["split"]==s];o["controls"][s]={k:evaluate(rr,{r["id"]:predict(r,k) for r in rr}) for k in CASES}
    o["controls"]["dev"]["train_word_nb"]=evaluate(dev,lex(train,dev));return o
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
