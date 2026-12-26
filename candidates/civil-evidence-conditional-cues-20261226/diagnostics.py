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
def baseline(rows,lang,n):
    # Train-only multinomial NB on prompt tokens; no latent axes or answers.
    def features(r):
        w=words(r["prompt"]);return list(zip(*(w[i:] for i in range(n))))
    rs=[r for r in rows if r["language"]==lang]
    counts={k:Counter() for k in LABELS}
    prior=Counter()
    for r in rs:
        if r["split"]=="train":
            counts[r["label"]].update(features(r));prior[r["label"]]+=1
    vocab=set().union(*(set(c) for c in counts.values()))
    denom={k:sum(c.values())+len(vocab) for k,c in counts.items()}
    prob={k:{g:math.log((c[g]+1)/denom[k]) for g in vocab} for k,c in counts.items()}
    def predict(r):
        c=Counter(g for g in features(r) if g in vocab)
        return max(LABELS,key=lambda k:math.log(prior[k])+sum(v*prob[k][g] for g,v in c.items()))
    out={}
    for split in ("dev","test"):
        m=[r for r in rs if r["split"]==split]
        pred={r["id"]:predict(r) for r in m}
        d=defaultdict(list)
        for r in m:d[r["group_id"],r["first_sign"],r["second_sign"],r["syntax"],r["style"],r["order"]].append(r)
        changed=[p for p in d.values() if p[0]["label"]!=p[1]["label"]]
        out[split]=dict(correct=sum(pred[r["id"]]==r["label"] for r in m),total=len(m),
             changed_pairs=len(changed),changed_both_correct=sum(all(pred[r["id"]]==r["label"] for r in p) for p in changed))
    return out

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--local-map",required=True)
    args=parser.parse_args();rows=build()
    pairs=defaultdict(list)
    for r in rows:pairs[r["group_id"],r["language"],r["first_sign"],r["second_sign"],r["syntax"],r["style"],r["order"]].append(r)
    changed=[p for p in pairs.values() if p[0]["label"]!=p[1]["label"]]
    count_changed=[p for p in pairs.values() if any(p[0][k]!=p[1][k] for k in ("label","support_count","against_count"))]
    print(json.dumps(dict(rows=len(rows),worlds=len({r["case_id"] for r in rows}),
       label_counts=Counter(r["label"] for r in rows),direction_pairs=len(pairs),
       label_changing_direction_pairs=len(changed),label_or_count_changing_direction_pairs=len(count_changed),
       equal_word_bag_pairs=sum(Counter(words(p[0]["prompt"]))==Counter(words(p[1]["prompt"])) for p in pairs.values()),
       cross_split=compare(rows,rows,True),prior=compare(rows,prior_rows(args.local_map)),
       ordered_ngrams={l:{str(n):baseline(rows,l,n) for n in (1,2,3)} for l in LANGS}),sort_keys=True,indent=2))
if __name__=="__main__":main()
