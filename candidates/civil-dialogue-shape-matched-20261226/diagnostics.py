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
import sys
# Reuse the exact published #173 feature extraction and model implementation.
sys.path.insert(0,str(ROOT.parent/"civil-evidence-structure-audit-20261226"))
from audit import features,run
from itertools import combinations
def lex(rows,lang,n):
    def feats(r):
        w=words(r["prompt"]);return list(zip(*(w[i:] for i in range(n))))
    rs=[r for r in rows if r["language"]==lang]
    counts={k:Counter() for k in LABELS}
    for r in rs:
        if r["split"]=="train":counts[r["label"]].update(feats(r))
    vocab=set().union(*(set(c) for c in counts.values()))
    denom={k:sum(c.values())+len(vocab) for k,c in counts.items()}
    prob={k:{g:math.log((c[g]+1)/denom[k]) for g in vocab} for k,c in counts.items()}
    out={}
    for s in ("dev","test"):
        m=[r for r in rs if r["split"]==s]
        def pred(r):
            c=Counter(g for g in feats(r) if g in vocab)
            return max(LABELS,key=lambda k:sum(v*prob[k][g] for g,v in c.items()))
        p={r["id"]:pred(r) for r in m};d=defaultdict(list)
        for r in m:d[r["group_id"],r["order"]].append(r)
        pairs=[(a,b) for rs in d.values() for a,b in combinations(rs,2) if a["label"]!=b["label"]]
        out[s]=dict(correct=sum(p[r["id"]]==r["label"] for r in m),total=len(m),
                    pairs=len(pairs),both_correct=sum(p[a["id"]]==a["label"] and p[b["id"]]==b["label"] for a,b in pairs))
    return out

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--local-map",required=True)
    args=parser.parse_args();rows=build();strata=defaultdict(list)
    for r in rows:strata[r["group_id"],r["language"],r["order"]].append(r)
    counts={}
    for name,pos in (("global",False),("position",True)):
        count=0
        for k,m in strata.items():
            f=[features(r["prompt"],pos) for r in m]
            if any(x!=f[0] for x in f):raise ValueError(("shape mismatch",k,name))
            count+=len(m)
        counts[name]=count
    # Additional template_id is used only by #173's pair scorer after prediction.
    audit_rows=[dict(r,template_id=f'{r["group_id"]}-{r["order"]}') for r in rows]
    report=dict(rows=len(rows),worlds=len({r["case_id"] for r in rows}),matched_strata=len(strata),
        shape_equal_rows=counts,word_char_bag_equal_rows=len(rows),
        cross_split=compare(rows,rows,True),prior=compare(rows,prior_rows(args.local_map)),
        word_ngrams={l:{str(n):lex(rows,l,n) for n in (1,2,3)} for l in LANGS},
        structural={l:{f"{s}-{m}":run("dialogue",audit_rows,l,s=="position",m) for s in ("global","position") for m in ("linear","forest")} for l in LANGS})
    print(json.dumps(report,sort_keys=True,indent=2))
if __name__=="__main__":main()
