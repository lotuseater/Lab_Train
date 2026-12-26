"""Pinned lexical audit, partial knowledge and surface baselines."""
from collections import Counter,defaultdict
from pathlib import Path
from itertools import product
import gzip,hashlib,json,re,unicodedata
from build import ROOT,rows,load,SPLITS,OPS,LABELS,label
from inverse_check import inverse,independent
from score import score

def norm(x):return " ".join(unicodedata.normalize("NFC",x).casefold().split())
def grams(x):
    w=re.findall(r"\w+",norm(x))
    return set(zip(w,w[1:],w[2:],w[3:],w[4:]))
def overlap(left,right):
    exact=Counter();index=defaultdict(list);lens=[]
    for i,r in enumerate(right):
        exact[norm(r)]+=1;g=grams(r);lens.append(len(g))
        for t in g:index[t].append(i)
    ex=near=0;maximum=0.
    for r in left:
        ex+=exact[norm(r)];g=grams(r)
        for i,n in Counter(i for t in g for i in index[t]).items():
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
def record_counts(r,ss):
    x=ss[r["group_id"]]["records"][r["world"]]
    return (x.count("0"),x.count("1"),x.count("?"))
def controls(rs,dev,ss):
    def feature(r,op=False):
        return (r["language"],r["operation"] if op else "",*record_counts(r,ss))
    c=defaultdict(Counter);c_op=defaultdict(Counter);bylang=defaultdict(Counter)
    for r in dev:
        c[feature(r)][r["answer"]]+=1;c_op[feature(r,True)][r["answer"]]+=1
        bylang[r["language"]][r["answer"]]+=1
    def maj(r,d,key):
        return (d.get(key) or bylang[r["language"]]).most_common(1)[0][0]
    stale={(r["group_id"],r["language"]):r["answer"] for r in rs if r["world"]=="base"}
    pred={"gold":{r["id"]:r["answer"] for r in rs},
          "stale_base":{r["id"]:stale[r["group_id"],r["language"]] for r in rs},
          "dev_language_majority":{r["id"]:bylang[r["language"]].most_common(1)[0][0] for r in rs},
          "unknown_cue_else_dev_majority":{r["id"]:LABELS[r["language"]]["U"] if record_counts(r,ss)[2] else bylang[r["language"]].most_common(1)[0][0] for r in rs},
          "dev_status_count_majority":{r["id"]:maj(r,c,feature(r)) for r in rs},
          "dev_status_count_and_op_majority":{r["id"]:maj(r,c_op,feature(r,True)) for r in rs}}
    return {k:score(rs,v) for k,v in pred.items()}
def run():
    rs=rows();ss={s["group_id"]:s for s in load()};n,old=prior()
    for r in rs:assert inverse(r,ss)==r["answer"]
    check=0
    for op in OPS:
        for v in product("01?",repeat=3):
            st="".join(v);assert label(op,st)==independent(op,st);check+=1
    d=[r for r in rs if r["split"]=="dev"];t=[r for r in rs if r["split"]=="test"]
    text=lambda x:[r["prompt"] for r in x]
    ctx=lambda x:[r["prompt"].rsplit("\n",1)[0] for r in x]
    return dict(source_files=n,prior_rows=len(old),inverse_checks=len(rs),exhaustive_truth_table_checks=check,
                prior_full=overlap(text(rs),old),prior_context_vs_full=overlap(ctx(rs),old),
                cross_split_full=overlap(text(d),text(t)),cross_split_context=overlap(ctx(d),ctx(t)),
                splits={sp:dict(rows=len(q),groups=len({r["group_id"] for r in q}),
                    labels={l:dict(Counter(r["answer"] for r in q if r["language"]==l)) for l in ("en","uk")},
                    controls=controls(q,d,ss)) for sp,q in (("dev",d),("test",t))})
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
