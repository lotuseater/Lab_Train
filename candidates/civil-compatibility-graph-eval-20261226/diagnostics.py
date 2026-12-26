"""Exact overlap and graph-specific counterfactual diagnostics."""
from build import *
from controls import controls,table
from inverse_check import inverse
from score import normalized
from graphs import canonical
import argparse, re, unicodedata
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

def surface(rs):
    grouped=defaultdict(list)
    for r in rs:grouped[r["group"],r["variant"],r["language"],r["task"]].append(r)
    out={}
    for feature in ("char","word1","word2","word3","word4"):
        d=Counter()
        for a,b in grouped.values():
            def feat(x):
                if feature=="char":return Counter(x["prompt"])
                w=words(x["prompt"]);n=int(feature[-1]);return Counter(zip(*(w[i:] for i in range(n))))
            same=feat(a)==feat(b)
            changed=normalized(a,a["gold"])!=normalized(b,b["gold"])
            d["pairs"]+=1;d["equal_feature"]+=same;d["changed_gold"]+=changed;d["equal_feature_changed_gold"]+=same and changed
        out[feature]={**d,"pairwise_oracle_upper_bound":[len(rs)-d["equal_feature_changed_gold"],len(rs)]}
    return out
def structure(rs):
    # One row per graph/world (English alternatives task).
    subset=[r for r in rs if r["language"]=="en" and r["task"]=="alternatives"]
    base=[r for r in subset if r["variant"]=="base"]
    return dict(worlds=len(subset),base_cardinality=dict(Counter(len(r["gold"]) for r in base)),
        world_cardinality=dict(Counter(len(r["gold"]) for r in subset)),worlds_with_repeated_codes=sum(any(len(set(p))<3 for p in r["gold"]) for r in subset),
        unique_topologies=len({canonical(decode(g),tuple(s["sizes"])) for s in cases() if s["split"]==rs[0]["split"] for g in s["graphs"]}),
        status_counts=dict(Counter("inconsistent" if not r["gold"] else "unique" if len(r["gold"])==1 else "multiple" for r in subset)))
def main():
    a=argparse.ArgumentParser();a.add_argument("--local-map",required=True);a.add_argument("--fast-overlap",action="store_true");args=a.parse_args()
    rs=rows();p=prior_rows(args.local_map);comp=compare_fast if args.fast_overlap else compare
    short=[{**r,"prompt":r["prompt"].rsplit("\n",1)[0]} for r in rs]
    result=dict(rows=len(rs),inverse_checks=sum(normalized(r,inverse(r))==normalized(r,r["gold"]) for r in rs),
        prior=comp(rs,p),prior_without_question=comp(short,p),cross_split=comp(rs,rs,True),cross_split_without_question=comp(short,short,True),variant_table=table(),
        split={s:{"structure":structure(q),"surface":surface(q),"controls":controls(q)} for s in ("dev","test") for q in ([r for r in rs if r["split"]==s],)})
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":main()
