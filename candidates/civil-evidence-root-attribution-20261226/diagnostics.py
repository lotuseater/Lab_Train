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
from score import score, KEYS

def lex(rows,ngram):
    # Stratified by language and known number of primary records; no other metadata as features.
    pred={}
    for lang in LANGS:
        for n in (2,3,4):
            rs=[r for r in rows if r["language"]==lang and r["nprimary"]==n]
            def feats(r):
                w=words(r["prompt"])
                return list(zip(*(w[i:] for i in range(ngram))))
            def target(r):
                return tuple("p" if a in r["support_roots"] else "n" if a in r["against_roots"] else "u" for a in ALL_ROOTS[:n])
            counts={c:Counter() for c in product(SIGNS,repeat=n)}
            for r in rs:
                if r["split"]=="train":counts[target(r)].update(feats(r))
            vocab=set().union(*(set(c) for c in counts.values()))
            denom={k:sum(c.values())+len(vocab) for k,c in counts.items()}
            prob={k:{g:math.log((c[g]+1)/denom[k]) for g in vocab} for k,c in counts.items()}
            for r in rs:
                if r["split"]=="train":continue
                f=Counter(g for g in feats(r) if g in vocab)
                c=max(counts,key=lambda k:sum(v*prob[k][g] for g,v in f.items()))
                label,p,a=roots_for(n,c,"AB",False)
                pred[r["id"]]=dict(label=label,support_count=len(p),against_count=len(a),support_roots=p,against_roots=a)
    return {s:score([r for r in rows if r["split"]==s],{r["id"]:pred[r["id"]] for r in rows if r["split"]==s}) for s in ("dev","test")}

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--local-map",required=True)
    args=parser.parse_args();rows=build()
    controls={}
    for s in SPLITS:
        rs=[r for r in rows if r["split"]==s]
        gold={r["id"]:{k:r[k] for k in KEYS} for r in rs}
        stale={}
        for r in rs:
            p=dict(gold[r["id"]]);_,p["support_roots"],p["against_roots"]=roots_for(r["nprimary"],r["initial_signs"],r["swap"],False)
            stale[r["id"]]=p
        controls[s]=dict(gold=score(rs,gold),stale=score(rs,stale),counts_only=score(rs,{i:{k:p[k] for k in KEYS[:3]} for i,p in gold.items()}),
                         label_counts=dict(Counter(r["label"] for r in rs)))
    report=dict(rows=len(rows),worlds=len({r["case_id"] for r in rows}),groups=len({r["group_id"] for r in rows}),
        cross_split=compare(rows,rows,True),prior=compare(rows,prior_rows(args.local_map)),
        controls=controls,word_ngrams={str(n):lex(rows,n) for n in (1,2,3)})
    print(json.dumps(report,sort_keys=True,indent=2))
if __name__=="__main__":main()
