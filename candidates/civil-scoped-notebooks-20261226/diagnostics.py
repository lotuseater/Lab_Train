"""Source-pinned overlap and fixed weak/symbolic controls (no model inference)."""
from collections import Counter,defaultdict
import gzip,hashlib,json,re,unicodedata
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from build import ROOT,rows,load,selected,answer,OPS
from score import score

def norm(x):return " ".join(unicodedata.normalize("NFC",x).casefold().split())
def grams(x):
    w=re.findall(r"\w+",norm(x))
    return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(left,right):
    inv=defaultdict(list);sizes=[]
    for i,x in enumerate(left):
        g=grams(x);sizes.append(len(g))
        for t in g:inv[t].append(i)
    exact=0;maximum=0.;near=0
    for x in right:
        g=grams(x)
        for i,n in Counter(j for t in g for j in inv.get(t,())).items():
            s=n/(len(g)+sizes[i]-n);maximum=max(maximum,s);near+=s>=.25
    return dict(left=len(left),right=len(right),word5_jaccard_max=maximum,word5_ge_025=near)
def prior():
    out=[];files=0
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError(p)
        if p.endswith(".gz"):b=gzip.decompress(b)
        for l in b.decode().splitlines():
            r=json.loads(l);q=r.get("prompt",r.get("text"))
            if not isinstance(q,str):raise ValueError(p)
            out.append(q)
        files+=1
    return files,out

CASES=("gold","stale","global_update","apply_draft","copy_is_latest","wrong_operation_add","always_missing")
def predict(r,s,kind):
    o=r["owner"];time=r["time"];op=r["operation"];nums=s["nums"][r["difficulty"]]
    if kind=="stale":time="early"
    if kind=="global_update":o=r["scope"]
    if kind=="apply_draft":o=1-o
    if kind=="copy_is_latest" and r["copy"]:time="early"
    if kind=="wrong_operation_add":op="add"
    if kind=="always_missing":return "? ?" if r["task"]=="select" else "?"
    vals=selected(nums,o,r["slot"],r["edit"],r["scope"],time)
    return answer(r["task"],op,vals)
def weak_nb(rs):
    out={s:{} for s in ("dev","test")}
    for l in ("en","uk"):
        for t in ("select","compute"):
            tr=[r for r in rs if r["split"]=="train" and r["language"]==l and r["task"]==t]
            v=CountVectorizer(token_pattern=r"(?u)\b\w+\b")
            m=MultinomialNB(alpha=1)
            m.fit(v.fit_transform([r["prompt"] for r in tr]),[r["answer"] for r in tr])
            for s in out:
                rr=[r for r in rs if r["split"]==s and r["language"]==l and r["task"]==t]
                y=m.predict(v.transform([r["prompt"] for r in rr]))
                out[s].update({r["id"]:str(a) for r,a in zip(rr,y)})
    return out
def run():
    rs=rows();stories,_=load();n,old=prior()
    nn=[norm(r["prompt"]) for r in rs];oldnorm=Counter(map(norm,old))
    assert len(set(nn))==len(rs)
    assert overlap(["one two three four five"],["one two three four five"])["word5_jaccard_max"]==1
    contexts=[s["context"] for s in stories.values()]
    sample=[r["prompt"] for r in rs if (r["difficulty"],r["slot"],r["edit"],r["scope"],r["time"],r["copy"])==("small",0,"replace",0,"current",False)]
    nb=weak_nb(rs);controls={}
    for s in ("dev","test"):
        rr=[r for r in rs if r["split"]==s]
        controls[s]={k:score(rr,{r["id"]:predict(r,stories[r["group_id"],r["language"]],k) for r in rr}) for k in CASES}
        controls[s]["train_only_word_nb"]=score(rr,nb[s])
    return dict(source_files=n,prior_rows=len(old),normalized_new_unique=len(set(nn)),prior_exact=sum(oldnorm[x] for x in nn),
                prior_context=overlap(contexts,old),prior_sample=overlap(sample,old),
                sample_rule="small, P, replace, scope A, current, no copy; both owners/tasks/languages, 192 prompts",
                split_rows=dict(Counter(r["split"] for r in rs)),controls=controls)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
