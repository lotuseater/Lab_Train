"""Exact overlap and anchor/renaming diagnostics."""
from build import *
from controls import controls,slot_table
from inverse_check import inverse
from score import normalized
from graph import canonical
import argparse,re,unicodedata
from collections import Counter,defaultdict
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def grams(s,n):
    w=words(s);return set(zip(*(w[i:] for i in range(n))))
def compare(left,right,cross_split=False):
    inverted=defaultdict(list);info=[]
    exact_index=defaultdict(list)
    for i,r in enumerate(right):
        gs=grams(r["prompt"],5);info.append((len(gs),r))
        exact_index[norm(r["prompt"])].append(r)
        for g in gs:inverted[g].append(i)
    exact=near=0;maximum=0.
    for r in left:
        ok=lambda other:not cross_split or r["split"]!=other["split"]
        exact+=sum(ok(other) for other in exact_index[norm(r["prompt"])])
        gs=grams(r["prompt"],5)
        for i,n in Counter(i for g in gs for i in inverted[g]).items():
            m,other=info[i]
            if not ok(other):continue
            score=n/(len(gs)+m-n)
            maximum=max(maximum,score);near+=score>=.25
    return dict(left_rows=len(left),right_rows=len(right),exact_matches=exact,word5_jaccard_max=maximum,word5_ge_025=near)
def compare_fast(left,right,cross_split=False):
    """Exact set intersection counts in chunked sparse matrix products.
    Optional SciPy/NumPy acceleration, same normalization and ordered-pair counts."""
    import numpy as np
    from scipy.sparse import csr_matrix
    vocab={};index=[];indptr=[0];right_lens=[];exact_index=defaultdict(list)
    for j,r in enumerate(right):
        gs=grams(r["prompt"],5);right_lens.append(len(gs))
        index.extend(sorted(vocab.setdefault(g,len(vocab)) for g in gs));indptr.append(len(index))
        exact_index[norm(r["prompt"])].append(r)
    R=csr_matrix((np.ones(len(index),dtype=np.int32),np.asarray(index,dtype=np.int32),np.asarray(indptr,dtype=np.int32)),shape=(len(right),len(vocab)))
    Rt=R.transpose().tocsc();rl=np.asarray(right_lens,dtype=np.int64)
    rr=np.asarray([r.get("split","") for r in right]);exact=near=0;maximum=0.
    for start in range(0,len(left),128):
        batch=left[start:start+128];idx=[];ptr=[0];ll=[]
        for r in batch:
            exact+=sum(not cross_split or r["split"]!=x["split"] for x in exact_index[norm(r["prompt"])])
            gs=grams(r["prompt"],5);ll.append(len(gs));idx.extend(sorted(vocab[g] for g in gs if g in vocab));ptr.append(len(idx))
        L=csr_matrix((np.ones(len(idx),dtype=np.int32),np.asarray(idx,dtype=np.int32),np.asarray(ptr,dtype=np.int32)),shape=(len(batch),len(vocab)))
        prod=(L@Rt).tocoo();a,b,n=prod.row,prod.col,prod.data.astype(np.int64)
        if cross_split:
            mask=np.asarray([r["split"] for r in batch])[a]!=rr[b];a,b,n=a[mask],b[mask],n[mask]
        den=np.asarray(ll,dtype=np.int64)[a]+rl[b]-n
        if len(n):
            maximum=max(maximum,float(np.max(n/den)));near+=int(np.count_nonzero(n*4>=den))
    return dict(left_rows=len(left),right_rows=len(right),exact_matches=exact,word5_jaccard_max=maximum,word5_ge_025=near)
def prior_rows(local_map):
    locations=dict(l.split("\t") for l in Path(local_map).read_text().splitlines()[1:])
    out=[]
    for l in (ROOT/"OVERLAP-SOURCES.tsv").read_text().splitlines()[1:]:
        path,commit,sha=l.split("\t")
        local=Path(locations[path]);data=local.read_bytes()
        actual=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        if actual!=sha:raise ValueError((path,actual,sha))
        raw=gzip.decompress(data) if local.suffix==".gz" else data
        rows=[json.loads(l) for l in raw.decode().splitlines() if l.strip()]
        prompts=[r.get("prompt",r.get("text")) for r in rows]
        if any(not isinstance(p,str) for p in prompts):raise ValueError(path)
        out.extend({"prompt":p} for p in prompts)
    return out

def pair_surface(rs,mode):
    g=defaultdict(list)
    for r in rs:
        if mode=="query":
            if not r["task"].startswith("query"):continue
            k=(r["group"],r["graph"],r["renamed"],r["language"])
        elif mode=="graph":k=(r["group"],r["renamed"],r["language"],r["task"])
        else:k=(r["group"],r["graph"],r["language"],r["task"])
        g[k].append(r)
    out={}
    for feat in ("char","word1","word2","word3","word4"):
        d=Counter()
        for a,b in g.values():
            def feature(r):
                if feat=="char":return Counter(r["prompt"])
                w=words(r["prompt"]);n=int(feat[-1]);return Counter(zip(*(w[i:] for i in range(n))))
            same=feature(a)==feature(b);changed=normalized(a,a["gold"])!=normalized(b,b["gold"])
            d["pairs"]+=1;d["changed"]+=changed;d["equal_feature"]+=same;d["equal_feature_changed"]+=same and changed
        out[feat]={**d,"pairwise_oracle_upper_bound":[2*d["pairs"]-d["equal_feature_changed"],2*d["pairs"]]}
    return out
def structure(sp):
    ss=[s for s in cases() if s["split"]==sp]
    ps=[solutions(s,g) for s in ss for g in range(2)]
    return dict(stories=len(ss),topologies=len({canonical(graph(s,g),s["n"]) for s in ss for g in range(2)}),
                unconstrained_cardinality=dict(Counter(len(paths(graph(s,g),s["n"])) for s in ss for g in range(2))),
                anchored_cardinality=dict(Counter(map(len,ps))),
                query_status_counts=dict(Counter(status(solutions(s,g),q) for s in ss for g in range(2) for q in (tuple(s["query"]),tuple(s["query"])[::-1]))))
def main():
    p=argparse.ArgumentParser();p.add_argument("--local-map",required=True);p.add_argument("--fast-overlap",action="store_true");a=p.parse_args()
    rs=rows();prior=prior_rows(a.local_map);comp=compare_fast if a.fast_overlap else compare
    short=[{**r,"prompt":r["prompt"].rsplit("\n",1)[0]} for r in rs]
    d=dict(rows=len(rs),inverse_checks=sum(normalized(r,inverse(r))==normalized(r,r["gold"]) for r in rs),
           prior=comp(rs,prior),prior_without_question=comp(short,prior),cross_split=comp(rs,rs,True),cross_split_without_question=comp(short,short,True),
           dev_slot_table=slot_table(),splits={s:dict(structure=structure(s),surface={mode:pair_surface(q,mode) for mode in ("query","graph","rename")},controls=controls(q)) for s in ("dev","test") for q in ([r for r in rs if r["split"]==s],)})
    print(json.dumps(d,sort_keys=True,indent=2))
if __name__=="__main__":main()
