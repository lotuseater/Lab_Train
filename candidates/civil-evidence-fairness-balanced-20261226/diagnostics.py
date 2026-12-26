"""Ordered-feature baseline and explicit cross-corpus lexical comparison."""
from collections import Counter, defaultdict
import argparse
import gzip
import json
import math
from pathlib import Path
from build import build, norm, words, LANGS, E_LABELS, F_LABELS

def grams(s,n=5):
    w=words(s)
    return set(zip(*(w[i:] for i in range(n))))

def index(rows):
    inverted=defaultdict(list)
    info={}
    for i,row in enumerate(rows):
        text=row["prompt"]
        tokens=grams(text)
        info[i]=(norm(text),len(tokens),row)
        for gram in tokens: inverted[gram].append(i)
    return inverted,info

def compare(left,right,cross_split=False):
    inv,info=index(right)
    maximum=0.0
    exact=0
    near=0
    examples=[]
    for row in left:
        text=norm(row["prompt"])
        tokens=grams(row["prompt"])
        overlaps=Counter(i for token in tokens for i in inv.get(token,()))
        for i,n in overlaps.items():
            other_text,m,other=info[i]
            if cross_split and row["split"]==other["split"]:
                continue
            if text==other_text: exact+=1
            score=n/(len(tokens)+m-n)
            maximum=max(maximum,score)
            if score>=0.25:
                near+=1
                if len(examples)<8:examples.append([row["id"],other.get("id",""),score])
    return dict(left_rows=len(left),right_rows=len(right),exact_matches=exact,word5_jaccard_max=maximum,word5_ge_025=near,examples=examples)

def read_prior(path):
    opener=gzip.open if path.suffix==".gz" else open
    out=[]
    with opener(path,"rt",encoding="utf-8") as f:
        for l in f:
            if not l.strip():continue
            row=json.loads(l)
            text=row.get("prompt",row.get("text"))
            if not isinstance(text,str):
                raise ValueError(f"unsupported row in {path}")
            out.append(dict(id=str(row.get("id",len(out))),prompt=text))
    return out

def ordered_baseline(rows,kind,lang,n):
    # Train-only multinomial word n-gram NB; model is deliberately small and
    # may exploit order/phrase cues. No tuning on dev/test.
    labels=E_LABELS if kind=="evidence" else F_LABELS
    subset=[r for r in rows if r["task"]==kind and r["language"]==lang]
    def features(r):
        w=words(r["prompt"])
        return list(zip(*(w[i:] for i in range(n))))
    counts={l:Counter() for l in labels}
    for r in subset:
        if r["split"]=="train":counts[r["label"]].update(features(r))
    vocab=set().union(*(set(c) for c in counts.values()))
    denom={l:sum(c.values())+len(vocab) for l,c in counts.items()}
    logprob={l:{g:math.log((counts[l][g]+1)/denom[l]) for g in vocab} for l in labels}
    def predict(r):
        x=Counter(g for g in features(r) if g in vocab)
        return max(labels,key=lambda l:sum(v*logprob[l][g] for g,v in x.items()))
    out={}
    for s in ("dev","test"):
        selected=[r for r in subset if r["split"]==s]
        pred=[predict(r) for r in selected]
        matrix={l:{m:0 for m in labels} for l in labels}
        for r,p in zip(selected,pred):matrix[r["label"]][p]+=1
        out[s]=dict(correct=sum(r["label"]==p for r,p in zip(selected,pred)),total=len(selected),confusion=matrix)
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("prior",nargs="*",type=Path)
    a=p.parse_args()
    rows=build()
    report=dict(
        cross_split=compare(rows,rows,cross_split=True),
        ordered_word_ngram_nb={kind:{lang:{str(n):ordered_baseline(rows,kind,lang,n) for n in (1,2,3)} for lang in LANGS} for kind in ("evidence","ethics")},
        prior=[dict(file=x.name,**compare(rows,read_prior(x))) for x in a.prior])
    print(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2))

if __name__=="__main__": main()
