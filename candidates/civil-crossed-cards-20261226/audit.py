"""Pinned overlap checks, train-only redacted controls, full-factorial margins."""
from collections import Counter,defaultdict
from pathlib import Path
from itertools import product
import gzip,hashlib,json,re,sys,subprocess,unicodedata
from build import ROOT,rows,read_split,load,answer,OPS,SPLITS
from inverse import inverse
from score import score
REPO=ROOT.parent.parent
def pins(name):
    for line in (ROOT/name).read_text().splitlines()[1:]:
        rel,h=line.split("\t");p=REPO/rel;b=p.read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("pin mismatch "+rel)
        yield p,b
def prior():
    for p,b in pins("OVERLAP-SOURCES.tsv"):
        if p.suffix==".gz":b=gzip.decompress(b)
        for l in b.splitlines():
            a=json.loads(l);p=a.get("prompt",a.get("text"))
            if not isinstance(p,str):raise ValueError("prior schema")
            yield p
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def grams(s):
    w=re.findall(r"\w+",norm(s));return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(samples,old):
    ix=defaultdict(list);lens=[];mx=0.;near=0
    for i,p in enumerate(samples):
        q=grams(p);lens.append(len(q))
        for g in q:ix[g].append(i)
    for p in old:
        q=grams(p)
        for i,n in Counter(i for g in q for i in ix.get(g,())).items():
            j=n/(len(q)+lens[i]-n);mx=max(mx,j);near+=j>=.25
    return dict(samples=len(samples),prior=len(old),word5_max=mx,ge_025=near)
def old_views():
    assert len(list(pins("PRIOR-DEV-SOURCES.tsv")))==9
    data=subprocess.check_output([sys.executable,str(ROOT/"prior_redacted.py")],text=True)
    return list(map(json.loads,data.splitlines()))
def view(r):
    z,redacted=inverse(r["prompt"]);p=z["answer"].split()[-1];t=z["target"]
    return dict(id=r["id"],split=r["split"],language=r["language"],target=t,orientation=z["orientation"],op=z["op"],target_case=z["case_a" if t==0 else "case_b"],foil_case=z["case_b" if t==0 else "case_a"],scalar="undefined" if p=="?" else "zero" if p=="0" else "nonzero",redacted=redacted)
def mode(c):return min(c,key=lambda k:(-c[k],str(k)))
def categorical(train,dev,keys,label):
    table=defaultdict(Counter);fallback=Counter()
    for r in train:table[tuple(r[k] for k in keys)][r[label]]+=1;fallback[r[label]]+=1
    correct=covered=0
    for r in dev:
        key=tuple(r[k] for k in keys);covered+=key in table
        correct+=mode(table.get(key,fallback))==r[label]
    return dict(correct=correct,rows=len(dev),seen_key=covered)
def lexical(train,dev,label):
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.naive_bayes import MultinomialNB
    correct=n=0
    for l in ("en","uk"):
        tr=[r for r in train if r["language"]==l];dv=[r for r in dev if r["language"]==l]
        v=CountVectorizer();x=v.fit_transform([r["redacted"] for r in tr]);m=MultinomialNB().fit(x,[r[label] for r in tr]);p=m.predict(v.transform([r["redacted"] for r in dv]))
        correct+=sum(a==b[label] for a,b in zip(p,dv));n+=len(dv)
    return dict(correct=int(correct),rows=n)
def baselines(v):
    tr=[r for r in v if r["split"]=="train"];dv=[r for r in v if r["split"]=="dev"]
    return {label:{"no_foil":categorical(tr,dv,("target","orientation","op"),label),"with_foil":categorical(tr,dv,("target","orientation","op","foil_case"),label),"redacted_word_nb":lexical(tr,dv,label)} for label in ("target_case","scalar")}
def margins(rs):
    # Stronger than global split margins: fixed group, language, target, orientation and operator.
    cells=defaultdict(Counter);split=defaultdict(Counter)
    for r in rs:
        t=r["target"];a,b=(r["case_a"],r["case_b"]) if t==0 else (r["case_b"],r["case_a"])
        cell=tuple(r[k] for k in ("split","group_id","language","target","orientation","op"))
        cells[cell][a,b]+=1;split[cell[0]][a,b]+=1
    full=set(product(range(12),repeat=2))
    if any(set(c)!=full or set(c.values())!={1} for c in cells.values()): raise ValueError("unbalanced")
    return {s:dict(cells=sum(k[0]==s for k in cells),joint_cell_min=min(c.values()),joint_cell_max=max(c.values()),case_conditional_max="1/12") for s,c in split.items()}
def predict(r,k):
    p,q=r["selected"];op=r["op"]
    if k=="reverse":p,q=q,p
    if k=="wrong_card":
        p,q=r["values"][1-r["target"]]
        if r["orientation"]:p,q=q,p
    if k=="missing_as_zero":p,q=(0 if x is None else x for x in (p,q))
    if k=="zero_as_missing":p,q=(None if x==0 else x for x in (p,q))
    return answer(op,(p,q))
def run():
    rs=list(rows());st,_=load();old=list(prior());oldn={norm(x) for x in old}
    sample=[r["prompt"] for r in rs if r["case_a"] in (0,2,5,9) and r["case_b"]==7 and r["op"]=="-" and r["target"]==0 and r["orientation"]==0]
    views=[view(r) for r in rs if r["split"] in ("train","dev")]
    summary=dict(kind="synthetic controls only",rows=Counter(r["split"] for r in rs),margins=margins(rs),old_redacted=baselines(old_views()),new_redacted=baselines(views),
        overlap=dict(prior_files=len((ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines())-1,prior_prompts=len(old),unique_new=len({norm(r["prompt"]) for r in rs}),exact=sum(norm(r["prompt"]) in oldn for r in rs),contexts=overlap([s["context"] for s in st.values()],old),sample=overlap(sample,old)),controls={})
    for s in ("dev","test"):
        rr=read_split(s);summary["controls"][s]={k:score(rr,{r["id"]:predict(r,k) for r in rr}) for k in ("gold","reverse","wrong_card","missing_as_zero","zero_as_missing")}
    return summary
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
