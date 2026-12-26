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
from score import score,gold
from inverse_check import check
def wrong_scope(r,mode):
    # Gold target/signs but incorrect effect on the untouched field.
    return dict(revised(r["a"],r["b"],r["target"],mode),mode=r["mode"])
def wrong_target(r):
    # Gold mode but wrong slot binding; the model is allowed gold initial signs.
    target=FIELDS[1-FIELDS.index(r["target"])]
    return dict(revised(r["a"],r["b"],target,r["mode"]),target=r["target"])
def controls(rs):
    return {name:score(rs,{r["id"]:pred(r) for r in rs}) for name,pred in [
      ("gold",gold),("retain_other",lambda r:wrong_scope(r,"patch")),
      ("drop_other",lambda r:wrong_scope(r,"replace")),("wrong_target",wrong_target)]}
def lexical(rows,n,target):
    allp={}
    def feats(r):
        w=words(r["prompt"]);return list(zip(*(w[i:] for i in range(n))))
    def cls(r):return (r["X"]["label"],r["Y"]["label"]) if target=="label_pair" else (r[target],)
    for lang in LANGS:
        train=[r for r in rows if r["split"]=="train" and r["language"]==lang]
        count=defaultdict(Counter);labels=Counter()
        for r in train:count[cls(r)].update(feats(r));labels[cls(r)]+=1
        vocab=set().union(*(set(c) for c in count.values()))
        den={k:sum(v.values())+len(vocab) for k,v in count.items()}
        probs={k:{g:math.log((v[g]+1)/den[k]) for g in vocab} for k,v in count.items()}
        for r in rows:
            if r["split"]=="train" or r["language"]!=lang:continue
            c=Counter(g for g in feats(r) if g in vocab)
            allp[r["id"]]=max(sorted(labels),key=lambda k:math.log(labels[k]/len(train))+sum(v*probs[k][g] for g,v in c.items()))
    out={}
    for s in ("dev","test"):
        rs=[r for r in rows if r["split"]==s];b=defaultdict(list);p=defaultdict(list);t=defaultdict(list)
        for r in rs:
            ok=allp[r["id"]]==cls(r)
            for key in ("all",r["mode"],r["language"]):b[key].append(ok)
            p[r["family_id"],r["target"],r["language"],r["wording"]].append(ok)
            t[r["family_id"],r["mode"],r["language"],r["wording"]].append(ok)
        both=lambda d:[sum(all(v) for v in d.values()),len(d)]
        out[s]=dict(by_stratum={k:[sum(v),len(v)] for k,v in sorted(b.items())},scope_pairs=both(p),target_pairs=both(t))
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--local-map",required=True);a=p.parse_args()
    rows=build();stories=load()
    for r in rows:check(r,stories[r["group_id"],r["language"]])
    check_keys=("context","authors","fields","reports","updates","questions","principle")
    n={k:defaultdict(set) for k in check_keys}
    for (g,l),f in stories.items():
        for k in n:
            for v in f[k] if isinstance(f[k],tuple) else (f[k],):n[k][l,v].add(f["split"])
    stripped=[dict(r,prompt="\n".join(r["prompt"].splitlines()[:-1])) for r in rows]
    prior=prior_rows(a.local_map)
    result=dict(rows=len(rows),worlds=len({r["case_id"] for r in rows}),families=len({r["family_id"] for r in rows}),groups=len({r["group_id"] for r in rows}),
      inverse_checks=len(rows),template_cross_split={k:sum(len(v)>1 for v in m.values()) for k,m in n.items()},
      cross_split=compare(rows,rows,True),cross_split_without_instruction=compare(stripped,stripped,True),
      prior=compare(rows,prior),prior_without_instruction=compare(stripped,prior),
      controls={s:controls([r for r in rows if r["split"]==s]) for s in SPLITS},
      label_pairs={s:dict(Counter(r["X"]["label"]+"|"+r["Y"]["label"] for r in rows if r["split"]==s)) for s in SPLITS},
      word_ngrams={target:{str(n):lexical(rows,n,target) for n in (1,2,3)} for target in ("label_pair","mode","target")})
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
