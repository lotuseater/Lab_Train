"""Source-pinned exact/word-5 lexical audit and deliberately weak surface controls."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip,hashlib,json,re,unicodedata
from build import ROOT,rows,load,SPLITS,OPS
from inverse_check import inverse
from score import score,canonical

def norm(x):return " ".join(unicodedata.normalize("NFC",x).casefold().split())
def grams(x):
    w=re.findall(r"\w+",norm(x))
    return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(left,right):
    exact=Counter();inverted=defaultdict(list);lens=[]
    for i,r in enumerate(right):
        exact[norm(r)]+=1;g=grams(r);lens.append(len(g))
        for t in g:inverted[t].append(i)
    ex=near=0;maximum=0.
    for r in left:
        ex+=exact[norm(r)];g=grams(r)
        for i,n in Counter(i for t in g for i in inverted[t]).items():
            sim=n/(len(g)+lens[i]-n)
            maximum=max(maximum,sim);near+=sim>=.25
    return dict(left=len(left),right=len(right),exact=ex,word5_jaccard_max=maximum,word5_ge_025=near)
def prior():
    out=[];files=0
    for line in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==h,p
        if p.endswith(".gz"):b=gzip.decompress(b)
        for line in b.decode().splitlines():
            r=json.loads(line);x=r.get("prompt",r.get("text"))
            if not isinstance(x,str):raise ValueError(p)
            out.append(x)
        files+=1
    return files,out
def controls(rs,dev):
    def val(r,mode):
        m=re.findall(r"\d+",r["prompt"].split("\n")[0])
        return m[0] if mode=="first_number" else m[-1]
    majority=defaultdict(Counter)
    for r in dev:majority[r["operation"],r["language"]][r["answer"]]+=1
    pbase={(r["group_id"],r["language"]):r["answer"] for r in rs if r["world"]=="base"}
    predictions={
        "gold":{r["id"]:r["answer"] for r in rs},
        "stale_base":{r["id"]:pbase[r["group_id"],r["language"]] for r in rs},
        "dev_operation_language_majority":{r["id"]:majority[r["operation"],r["language"]].most_common(1)[0][0] for r in rs},
        "first_number":{r["id"]:val(r,"first_number") for r in rs},
        "last_number":{r["id"]:val(r,"last_number") for r in rs}}
    return {k:score(rs,p) for k,p in predictions.items()}
def run():
    rs=rows();ss={r["group_id"]:r for r in load()};n,old=prior()
    for r in rs:assert inverse(r,ss)==r["answer"]
    d=[r for r in rs if r["split"]=="dev"];t=[r for r in rs if r["split"]=="test"]
    text=lambda rr:[r["prompt"] for r in rr]
    ctx=lambda rr:[r["prompt"].split("\n")[0] for r in rr]
    return dict(source_files=n,prior_rows=len(old),inverse_checks=len(rs),
                prior_full=overlap(text(rs),old),prior_context_vs_full=overlap(ctx(rs),old),
                cross_split_full=overlap(text(d),text(t)),cross_split_context=overlap(ctx(d),ctx(t)),
                splits={s:dict(rows=len(q),groups=len({r["group_id"] for r in q}),controls=controls(q,d)) for s,q in (("dev",d),("test",t))})
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
