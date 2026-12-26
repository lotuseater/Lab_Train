"""Exact lexical audit and shallow public-dev-only cardinality probes.
Overlap functions adapted from the previously validated #190 diagnostic.
"""
from build import *
from controls import controls
from inverse_check import inverse
from score import normalized
import argparse, math, re, unicodedata
from collections import Counter, defaultdict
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

def cardinality(rs,n,feature):
    # Diagnostic only: fit public dev, not any training corpus or LLM. The
    # requested output is the number of alternatives, never the assignments.
    train=[r for r in rs if r["split"]=="dev" and r["task"]=="alternatives"]
    test=[r for r in rs if r["split"]=="test" and r["task"]=="alternatives"]
    def featurize(r):
        lines=r["prompt"].splitlines()
        if feature=="shape":
            return Counter((("chars",str(len(lines[5]))),("words",str(len(words(lines[5])))),
                            ("codes",str(len(re.findall(r"\b[A-Z][0-9]{2}\b",lines[5])))),
                            ("punct",str(sum(not c.isalnum() and not c.isspace() for c in lines[5])))))
        w=words(lines[5] if feature=="update" else r["prompt"])
        return Counter(zip(*(w[i:] for i in range(n))))
    by_lang={}
    for lang in LANGS:
        tr=[r for r in train if r["language"]==lang];te=[r for r in test if r["language"]==lang]
        fs=[featurize(r) for r in tr]
        vocab=set().union(*(set(f) for f in fs))
        counts=defaultdict(Counter);classes=Counter()
        for r,f in zip(tr,fs):
            y=len(r["gold"]);classes[y]+=1;counts[y].update(f)
        def predict(r):
            f=featurize(r)
            def ll(y):
                nsum=sum(counts[y].values())+len(vocab)+1
                return math.log(classes[y]/len(tr))+sum(v*math.log((counts[y][k]+1)/nsum) for k,v in f.items() if k in vocab)
            return max(sorted(classes),key=ll)
        by_lang[lang]={"correct":sum(predict(r)==len(r["gold"]) for r in te),"total":len(te),
            "majority_correct":sum(len(r["gold"])==classes.most_common(1)[0][0] for r in te)}
    return by_lang

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--local-map",required=True);parser.add_argument("--fast-overlap",action="store_true")
    args=parser.parse_args()
    rs=rows();prior=prior_rows(args.local_map)
    comp=compare_fast if args.fast_overlap else compare
    stripped=[{**r,"prompt":r["prompt"].rsplit("\n",1)[0]} for r in rs]
    out=dict(rows=len(rs),groups=len(stories()),inverse_checks=sum(normalized(r,inverse(r))==normalized(r,r["gold"]) for r in rs),
             prior=comp(rs,prior),prior_without_question=comp(stripped,prior),cross_split=comp(rs,rs,True),
             cross_split_without_question=comp(stripped,stripped,True),
             controls={s:controls([r for r in rs if r["split"]==s]) for s in ("dev","test")},
             cardinality_probes={f:{str(n):cardinality(rs,n,f) for n in (1,2,3,4) if f!="shape" or n==1}
                                 for f in ("full","update","shape")})
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=="__main__":main()
