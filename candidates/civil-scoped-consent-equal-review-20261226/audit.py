"""Actual local symbolic controls and weak train-only lexical baseline."""
from collections import Counter,defaultdict
import gzip,hashlib,json,re,unicodedata
from build import ROOT,SPLITS,LANGS,read_split,load,joint
from score import score
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def prior():
    for l in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=l.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("pin drift")
        if p.endswith(".gz"):b=gzip.decompress(b)
        for x in b.splitlines():
            r=json.loads(x);q=r.get("prompt",r.get("text"))
            if not isinstance(q,str):raise ValueError("schema")
            yield q
def grams(s):
    w=re.findall(r"\w+",norm(s));return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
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
CASES=("gold","scope_transfer","unknown_as_no","any_yes_joint","participation_as_consent","preference_as_authorship","equal_denial_ok","authorship_spillover","always_allow_review")
def predict(r,k):
    v=r["answer"].split()
    if k=="scope_transfer":v[2:6]=list(r["choices"])*2;v[6:8]=[joint(*v[2:4]),joint(*v[4:6])]
    if k=="unknown_as_no":v[2:8]=["N" if x=="U" else x for x in v[2:8]]
    if k=="any_yes_joint":v[6:8]=["Y" if "Y" in v[i:i+2] else joint(*v[i:i+2]) for i in (2,4)]
    if k=="participation_as_consent":v[2:8]=["Y"]*6
    if k=="preference_as_authorship":v[:2]=["S","R"] if not r["swap"] else ["R","S"]
    if k=="equal_denial_ok":v[10]="Y" if v[8]==v[9] else "N"
    if k=="authorship_spillover":
        v[8:10]=["N" if x in ("S","C") else z for x,z in zip(v[:2],v[8:10])];v[10]="Y" if v[8:10]==["Y","Y"] else "N"
    if k=="always_allow_review":v[8:]=["Y"]*3
    return " ".join(v)
def weak(train,dev):
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.naive_bayes import MultinomialNB
    pred={}
    for l in LANGS:
        tr=[r for r in train if r["language"]==l];dv=[r for r in dev if r["language"]==l]
        v=CountVectorizer();x=v.fit_transform([r["prompt"] for r in tr]);z=v.transform([r["prompt"] for r in dv])
        fs=[MultinomialNB().fit(x,[r["answer"].split()[i] for r in tr]) for i in range(11)]
        for r,y in zip(dv,zip(*(m.predict(z) for m in fs))):pred[r["id"]]=" ".join(y)
    return pred
def run():
    rs=[r for s in SPLITS for r in read_split(s)];old=list(prior());on={norm(x) for x in old};st,_=load()
    sm=[r["prompt"] for r in rs if (r["a"],r["b"]) in ((0,1),(2,2)) and r["scopes"]==[0,1] and r["choices"] in (["Y","N"],["U","U"]) and r["swap"]==0 and r["policy"] in (["Y","Y"],["N","N"])]
    o=dict(kind="symbolic and train-only lexical controls",rows=Counter(r["split"] for r in rs),overlap=dict(prior_files=len((ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines())-1,prior_prompts=len(old),unique_new=len({norm(r["prompt"]) for r in rs}),exact=sum(norm(r["prompt"]) in on for r in rs),contexts=overlap([s["context"] for s in st.values()],old),sample=overlap(sm,old)),controls={})
    for s in ("dev","test"):
        rr=[r for r in rs if r["split"]==s];o["controls"][s]={k:score(rr,{r["id"]:predict(r,k) for r in rr}) for k in CASES}
    tr=[r for r in rs if r["split"]=="train"];dv=[r for r in rs if r["split"]=="dev"];o["controls"]["dev"]["train_word_nb"]=score(dv,weak(tr,dv))
    return o
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
