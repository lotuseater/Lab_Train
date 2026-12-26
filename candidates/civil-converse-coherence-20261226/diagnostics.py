"""Prompt-only diagnostics; exact comparison to hash-verified selected prior files."""
from build import *
import argparse, math, hashlib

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
from score import score,gold as fields,pairs
from inverse_check import check
def synth(r,q):return gold(r["source_directions"][0],r["source_signs"][0],r["source_directions"][1],r["source_signs"][1],q)
def first_mention(r,st):
    w=words(r["prompt"].splitlines()[4])
    hits=[]
    for k,n in st["names"].items():
        for v in n.values():
            t=words(v)
            for i in range(len(w)-len(t)+1):
                if w[i:i+len(t)]==t:hits.append((i,k))
    if not hits:raise ValueError("no participant mention")
    x=min(hits)[1]
    return x+("Y" if x=="X" else "X")
def ignore_source_direction(r):
    q=r["query_direction"];return gold(q,r["source_signs"][0],q,r["source_signs"][1],q)
def controls(rs,st):
    return {k:score(rs,{r["id"]:fn(r) for r in rs}) for k,fn in (
        ("gold",fields),("reverse_all",lambda r:synth(r,r["query_direction"][::-1])),
        ("reverse_converse",lambda r:synth(r,r["query_direction"][::-1] if r["query_view"]=="converse" else r["query_direction"])),
        ("first_mention_as_actor_oracle_content",lambda r:synth(r,first_mention(r,st[r["group_id"],r["language"]]))),
        ("ignore_source_direction",ignore_source_direction))}
def surface(rs):
    ps=pairs(rs);out={}
    for k in ("query_reverse","A_direction","B_direction"):
        out[k]={}
        for l in ("all",*LANGS):
            p=[v for v in ps[k] if l=="all" or v[0]["language"]==l]
            matches={str(n):sum(ngrams(x["prompt"],n)==ngrams(y["prompt"],n) for x,y in p) for n in range(1,5)}
            out[k][l]=dict(pairs=len(p),equal_word_bags=matches,character_bag_equal=sum(Counter(x["prompt"])==Counter(y["prompt"]) for x,y in p),
                equal_unigram_different_gold=sum(ngrams(x["prompt"],1)==ngrams(y["prompt"],1) and fields(x)!=fields(y) for x,y in p),
                unigram_full_oracle_ceiling=[2*len(p)-sum(ngrams(x["prompt"],1)==ngrams(y["prompt"],1) and fields(x)!=fields(y) for x,y in p),2*len(p)])
    return out
def lexical(rows,n,target,query_only=False):
    pred={}
    def feat(r):return ngrams(r["prompt"].splitlines()[4] if query_only else r["prompt"],n)
    for l in LANGS:
        train=[r for r in rows if r["split"]=="train" and r["language"]==l];cs=defaultdict(Counter);cnt=Counter()
        for r in train:cs[r[target]].update(feat(r));cnt[r[target]]+=1
        vocab=set().union(*(set(c) for c in cs.values()));den={k:sum(v.values())+len(vocab) for k,v in cs.items()}
        probs={k:{g:math.log((v[g]+1)/den[k]) for g in vocab} for k,v in cs.items()}
        for r in rows:
            if r["split"]=="train" or r["language"]!=l:continue
            feats=sorted((g,v) for g,v in feat(r).items() if g in vocab)
            pred[r["id"]]=max(sorted(cnt),key=lambda k:math.log(cnt[k]/len(train))+sum(v*probs[k][g] for g,v in feats))
    out={}
    for s in ("dev","test"):
        rs=[r for r in rows if r["split"]==s];d=defaultdict(list);ps=pairs(rs)
        for r in rs:
            for k in ("all",r["language"],r["domain"],r["query_view"]):d[k].append(r)
        out[s]=dict(acc={k:[sum(pred[r["id"]]==r[target] for r in p),len(p)] for k,p in sorted(d.items())},
          group_correct={k:[sum(all(pred[r["id"]]==r[target] for r in p) for p in ps[k]),len(ps[k])] for k in ("all12","all6","all3","query_reverse")},
          consistent_views={k:[sum(len({pred[r["id"]] for r in p})==1 for p in ps[k]),len(ps[k])] for k in ("all6","all3")})
        if target=="query_direction":out[s]["oracle_content_control"]=score(rs,{r["id"]:synth(r,pred[r["id"]]) for r in rs})
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--local-map",required=True);p.add_argument("--fast-overlap",action="store_true");a=p.parse_args();rows=build();st,fs=load()
    comp=compare_fast if a.fast_overlap else compare
    for r in rows:check(r,st[r["group_id"],r["language"]],fs[r["split"],r["language"]])
    stripped=[dict(r,prompt="\n".join(r["prompt"].splitlines()[:-1])) for r in rows]
    prior=prior_rows(a.local_map)
    out=dict(rows=len(rows),groups=len({r["group_id"] for r in rows}),worlds=len({r["world_id"] for r in rows}),cases=len({r["case_id"] for r in rows}),inverse_checks=len(rows),
        cross_split=comp(rows,rows,True),cross_split_without_instruction=comp(stripped,stripped,True),prior=comp(rows,prior),prior_without_instruction=comp(stripped,prior),
        surface={s:surface([r for r in rows if r["split"]==s]) for s in SPLITS},
        controls={s:controls([r for r in rows if r["split"]==s],st) for s in SPLITS},
        labels={s:dict(Counter(r["label"] for r in rows if r["split"]==s)) for s in SPLITS},
        word_ngrams={k:{str(n):lexical(rows,n,t,q) for n in (1,2,3,4)} for k,t,q in (("direction_full","query_direction",False),("direction_question","query_direction",True),("label_full","label",False))})
    print(json.dumps(out,sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
