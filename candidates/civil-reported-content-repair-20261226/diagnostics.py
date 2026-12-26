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
from score import score,gold as fields,sets
from inverse_check import check
def synth(r,owner):
    return gold(r["initial_A"],r["initial_B"],r["initial_C"],r["revision"],owner)
def controls(rs):
    return {k:score(rs,{r["id"]:fn(r) for r in rs}) for k,fn in (("gold",fields),("always_primary",lambda r:synth(r,"A")),("always_reteller",lambda r:synth(r,"C")))}
def surface(rs):
    pairs=sets(rs)["owner"]
    matched={str(n):sum(ngrams(x["prompt"],n)==ngrams(y["prompt"],n) for x,y in pairs) for n in range(1,6)}
    def val(r,k):return (r[k] if not isinstance(r[k],list) else tuple(r[k])) 
    def ceil(keys):
        return [sum(max(Counter(tuple(val(r,k) for k in keys) for r in p).values()) for p in pairs),len(rs)]
    return dict(pairs=len(pairs),word_ngram_equal=matched,
        character_bag_equal=sum(Counter(x["prompt"])==Counter(y["prompt"]) for x,y in pairs),
        byte_length_equal=sum(len(x["prompt"].encode())==len(y["prompt"].encode()) for x,y in pairs),
        invariant_feature_oracle_ceiling={k:ceil(keys) for k,keys in (("owner",("owner",)),("label",("label",)),("primary",("current_A","label","for_roots","against_roots")),("retelling",("current_C","quote_original","quote_current")),("full",("owner","current_A","current_C","quote_original","quote_current","label","for_roots","against_roots")))})
def lexical(rows,n,target):
    pred={}
    for l in LANGS:
        train=[r for r in rows if r["split"]=="train" and r["language"]==l];cs=defaultdict(Counter);cnt=Counter()
        for r in train:cs[r[target]].update(ngrams(r["prompt"],n));cnt[r[target]]+=1
        vocab=set().union(*(set(c) for c in cs.values()));den={k:sum(v.values())+len(vocab) for k,v in cs.items()}
        probs={k:{g:math.log((v[g]+1)/den[k]) for g in vocab} for k,v in cs.items()}
        for r in rows:
            if r["split"]=="train" or r["language"]!=l:continue
            feats=sorted((g,v) for g,v in ngrams(r["prompt"],n).items() if g in vocab)
            pred[r["id"]]=max(sorted(cnt),key=lambda k:math.log(cnt[k]/len(train))+sum(v*probs[k][g] for g,v in feats))
    out={}
    for s in ("dev","test"):
        rs=[r for r in rows if r["split"]==s];d=defaultdict(list);ps=sets(rs)["owner"]
        for r in rs:
            for k in ("all",r["language"],r["domain"],r["form"]):d[k].append(r)
        out[s]=dict(acc={k:[sum(pred[r["id"]]==r[target] for r in p),len(p)] for k,p in sorted(d.items())},
            both_owner_pair=[sum(all(pred[r["id"]]==r[target] for r in p) for p in ps),len(ps)],
            constant_owner_pair=[sum(pred[p[0]["id"]]==pred[p[1]["id"]] for p in ps),len(ps)])
        if target=="owner":out[s]["oracle_content_control"]=score(rs,{r["id"]:synth(r,pred[r["id"]]) for r in rs})
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--local-map",required=True);a=p.parse_args();rows=build();st,fs=load()
    for r in rows:check(r,st[r["group_id"],r["language"]],fs[r["form"],r["language"]])
    stripped=[dict(r,prompt="\n".join(r["prompt"].splitlines()[:-1])) for r in rows]
    prior=prior_rows(a.local_map)
    out=dict(rows=len(rows),groups=len({r["group_id"] for r in rows}),families=len({r["family_id"] for r in rows}),worlds=len({r["world_id"] for r in rows}),inverse_checks=len(rows),
        cross_split=compare(rows,rows,True),cross_split_without_instruction=compare(stripped,stripped,True),prior=compare(rows,prior),prior_without_instruction=compare(stripped,prior),
        surface={s:surface([r for r in rows if r["split"]==s]) for s in SPLITS},
        controls={s:controls([r for r in rows if r["split"]==s]) for s in SPLITS},
        labels={s:dict(Counter(r["label"] for r in rows if r["split"]==s)) for s in SPLITS},
        word_ngrams={k:{str(n):lexical(rows,n,k) for n in (1,2,3)} for k in ("owner","label")})
    print(json.dumps(out,sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
