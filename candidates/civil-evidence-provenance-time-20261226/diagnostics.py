"""Prompt-only diagnostics; exact comparison to hash-verified selected prior files."""
from build import *
import argparse, math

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
def baseline(rows,lang,n):
    def features(r):
        w=words(r["prompt"]);return list(zip(*(w[i:] for i in range(n))))
    rs=[r for r in rows if r["language"]==lang]
    counts={k:Counter() for k in LABELS}
    for r in rs:
        if r["split"]=="train":counts[r["label"]].update(features(r))
    vocab=set().union(*(set(c) for c in counts.values()))
    prob={k:{g:math.log((c[g]+1)/(sum(c.values())+len(vocab))) for g in vocab} for k,c in counts.items()}
    def predict(r):
        c=Counter(g for g in features(r) if g in vocab)
        return max(LABELS,key=lambda k:sum(v*prob[k][g] for g,v in c.items()))
    out={}
    for split in ("dev","test"):
        m=[r for r in rs if r["split"]==split]
        out[split]=dict(correct=sum(predict(r)==r["label"] for r in m),total=len(m))
    return out
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--local-map",required=True)
    args=parser.parse_args();rows=build()
    transitions=Counter()
    cases=defaultdict(dict)
    for r in rows:cases[r["case_id"]][r["cutoff"]]=r["label"]
    transitions.update(a["10:00"]+"->"+a["13:00"] for a in cases.values())
    print(json.dumps(dict(rows=len(rows),worlds=len(cases),transitions=transitions,
       cross_split=compare(rows,rows,True),prior=compare(rows,prior_rows(args.local_map)),
       ordered_ngrams={l:{str(n):baseline(rows,l,n) for n in (1,2,3)} for l in LANGS}),sort_keys=True,indent=2))
if __name__=="__main__":main()
