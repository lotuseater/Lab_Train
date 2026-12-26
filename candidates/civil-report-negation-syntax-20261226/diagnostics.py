"""Prompt-only diagnostics; exact comparison to hash-verified selected prior files."""
from build import *
from build import grams as multiset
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
from score import score,gold as fields,pair_sets
from inverse_check import check
def controls(rs):
    return {k:score(rs,{r["id"]:fn(r) for r in rs}) for k,fn in (
        ("gold",fields),
        ("nonassertion_as_negative",lambda r:gold(*["n" if x=="u" else x for x in r["signs"]],r["query_sign"])),
        ("ignore_query_negation",lambda r:gold(*r["signs"],"p")),
        ("nonassertion_as_positive",lambda r:gold(*["p" if x=="u" else x for x in r["signs"]],r["query_sign"])))}
def binding(r):return (r["label"],tuple(r["for_roots"]),tuple(r["against_roots"]),tuple(r["unresolved_roots"]))
def frombinding(k):return dict(label=k[0],for_roots=list(k[1]),against_roots=list(k[2]),unresolved_roots=list(k[3]))
def invariant_groups(rows):
    d=defaultdict(list)
    for r in rows:d[r["group_id"],tuple(x=="u" for x in r["signs"]),r["query_sign"],r["style"],r["order"],r["language"]].append(r)
    return d
def surface(rows):
    pairs=pair_sets(rows)
    inv=invariant_groups(rows)
    def equal(rs,n):return all(multiset(rs[0]["prompt"],n)==multiset(r["prompt"],n) for r in rs[1:])
    results={k:dict(total=len(p),same_bag={str(n):sum(equal(x,n) for x in p) for n in (1,2,3)}) for k,p in pairs.items()}
    return dict(pairs=results,classes=len(inv),sizes=dict(Counter(len(p) for p in inv.values())),unigram_invariant=sum(equal(p,1) for p in inv.values()),
                oracle_ceiling={k:[sum(max(Counter(fn(r) for r in p).values()) for p in inv.values()),len(rows)] for k,fn in (("label",lambda r:r["label"]),("full",binding))})
def lexical(rows,n,joint):
    pred={}
    def feat(r):
        w=words(r["prompt"]);return Counter(zip(*(w[i:] for i in range(n))))
    def cls(r):return binding(r) if joint else (r["label"],)
    for l in LANGS:
        train=[r for r in rows if r["split"]=="train" and r["language"]==l];cs=defaultdict(Counter);cnt=Counter()
        for r in train:cs[cls(r)].update(feat(r));cnt[cls(r)]+=1
        vocab=set().union(*(set(c) for c in cs.values()));den={k:sum(v.values())+len(vocab) for k,v in cs.items()}
        probs={k:{g:math.log((v[g]+1)/den[k]) for g in vocab} for k,v in cs.items()}
        for r in rows:
            if r["split"]=="train" or r["language"]!=l:continue
            feats=sorted((g,v) for g,v in feat(r).items() if g in vocab)
            pred[r["id"]]=max(sorted(cnt),key=lambda k:math.log(cnt[k]/len(train))+sum(v*probs[k][g] for g,v in feats))
    out={}
    for s in ("dev","test"):
        rs=[r for r in rows if r["split"]==s]
        sg=defaultdict(list)
        for r in rs:sg[r["language"]].append(r);sg[r["domain"]].append(r);sg["all"].append(r)
        if joint:out[s]=score(rs,{r["id"]:frombinding(pred[r["id"]]) for r in rs})
        else:
            out[s]=dict(strata={k:[sum(pred[r["id"]]==cls(r) for r in p),len(p)] for k,p in sg.items()},
                  pairs={k:[sum(all(pred[r["id"]]==cls(r) for r in p) for p in ps),len(ps)] for k,ps in pair_sets(rs).items()})
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--local-map",required=True);a=p.parse_args()
    rows=build();stories,forms=load()
    for r in rows:check(r,stories[r["group_id"],r["language"]],forms[r["form"],r["language"]])
    stripped=[dict(r,prompt="\n".join(r["prompt"].splitlines()[:-1])) for r in rows]
    prior=prior_rows(a.local_map)
    result=dict(rows=len(rows),worlds=len({r["world_id"] for r in rows}),cases=len({r["case_id"] for r in rows}),groups=len({r["group_id"] for r in rows}),
          inverse_checks=len(rows),cross_split=compare(rows,rows,True),cross_split_without_instruction=compare(stripped,stripped,True),prior=compare(rows,prior),prior_without_instruction=compare(stripped,prior),
          surface={s:surface([r for r in rows if r["split"]==s]) for s in SPLITS},
          controls={s:controls([r for r in rows if r["split"]==s]) for s in SPLITS},
          labels={s:dict(Counter(r["label"] for r in rows if r["split"]==s)) for s in SPLITS},
          word_ngrams={k:{str(n):lexical(rows,n,j) for n in (1,2,3)} for k,j in (("joint",True),("label",False))})
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
