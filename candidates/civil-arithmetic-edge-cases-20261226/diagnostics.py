"""Predeclared symbolic and train-only lexical controls; no model inference."""
from collections import Counter,defaultdict
import gzip,hashlib,json,re,unicodedata
from build import ROOT,rows,select,answer,atom,calc,load
from score import score,parse
def norm(x):return " ".join(unicodedata.normalize("NFC",x).casefold().split())
def prior():
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("prior drift "+p)
        if p.endswith(".gz"):b=gzip.decompress(b)
        for r in map(json.loads,b.decode().splitlines()):
            q=r.get("prompt",r.get("text"))
            if not isinstance(q,str):raise ValueError("not prompt "+p)
            yield q
def grams(s):
    w=re.findall(r"\w+",norm(s));return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(new,old):
    idx=defaultdict(list);sizes=[];mx=0.;near=0
    for i,p in enumerate(new):
        g=grams(p);sizes.append(len(g))
        for t in g:idx[t].append(i)
    for p in old:
        g=grams(p)
        for i,n in Counter(j for t in g for j in idx.get(t,())).items():
            s=n/(len(g)+sizes[i]-n);mx=max(mx,s);near+=s>=.25
    return dict(left=len(new),right=len(old),word5_jaccard_max=mx,word5_ge_025=near)
CASES=("gold","reverse_own","reverse_gold_scalar","invalid_slots_gold_scalar","always_PQ","wrong_card","missing_as_zero","zero_as_missing","always_add","constant_zero")
def predict(r,kind):
    op=r["op"];v=tuple(r["selected"]);p,q=v
    if kind=="reverse_own":v=(q,p)
    if kind=="reverse_gold_scalar":return " ".join(map(atom,(q,p,calc(op,v))))
    if kind=="invalid_slots_gold_scalar":return "bad bad "+atom(calc(op,v))
    if kind=="always_PQ":v=select(r["values"],r["target"],0)
    if kind=="wrong_card":v=select(r["values"],1-r["target"],r["orientation"])
    if kind=="missing_as_zero":v=tuple(0 if x is None else x for x in v)
    if kind=="zero_as_missing":v=tuple(None if x==0 else x for x in v)
    if kind=="always_add":op="+"
    if kind=="constant_zero":return "0 0 0"
    return answer(op,v)
def weak(rs):
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.naive_bayes import MultinomialNB
    out={s:{} for s in ("dev","test")}
    for l in ("en","uk"):
        tr=[r for r in rs if r["split"]=="train" and r["language"]==l]
        v=CountVectorizer();x=v.fit_transform([r["prompt"] for r in tr])
        fs=[MultinomialNB().fit(x,[r["answer"].split()[j] for r in tr]) for j in range(3)]
        for s in out:
            rr=[r for r in rs if r["split"]==s and r["language"]==l];xx=v.transform([r["prompt"] for r in rr])
            out[s].update({r["id"]:" ".join(w) for r,w in zip(rr,zip(*(f.predict(xx) for f in fs)))})
    return out
def run():
    rs=rows();old=list(prior());oldn={norm(x) for x in old};st,_=load()
    samples=[r["prompt"] for r in rs if r["case_index"] in (0,2,5,9) and r["shift"]==1 and r["op"]=="-" and r["target"]==0 and r["orientation"]==0]
    weakp=weak(rs);out={}
    for s in ("dev","test"):
        rr=[r for r in rs if r["split"]==s];out[s]={k:score(rr,{r["id"]:predict(r,k) for r in rr}) for k in CASES}
        out[s]["train_word_nb"]=score(rr,weakp[s])
    return dict(evidence_kind="symbolic_and_weak_lexical_controls_only",source_files=len((ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines())-1,
        prior_rows=len(old),unique_new=len({norm(r["prompt"]) for r in rs}),prior_exact=sum(norm(r["prompt"]) in oldn for r in rs),
        context_overlap=overlap([s["context"] for s in st.values()],old),sample_overlap=overlap(samples,old),
        sample_rule="case index 0,2,5,9, shift1, subtraction, card A, P first, every group/language",splits=dict(Counter(r["split"] for r in rs)),controls=out)
if __name__=="__main__":print(json.dumps(run(),separators=(",",":"),sort_keys=True))
