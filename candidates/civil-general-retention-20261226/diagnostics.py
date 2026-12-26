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
from score import exact,summarize,compare as compare_predictions
from inverse_check import check
from strata import literal
def controls(rows):
    result={}
    for s in SPLITS:
        rs=[r for r in rows if r["split"]==s]
        gold={r["id"]:r["answer"] for r in rs}
        base={(r["group_id"],r["language"],r["question"]):r["answer"] for r in rs if r["world"]=="base"}
        stale={r["id"]:base[r["group_id"],r["language"],r["question"]] for r in rs}
        # Predefined trivial prompt-only baselines; do not fit to public held data.
        def number(r,last=False):
            n=re.findall(r"\b\d+\b",r["prompt"].split("\n")[0])
            return n[-1 if last else 0] if n else ""
        pred={
            "first_number":{r["id"]:number(r) for r in rs},
            "last_number":{r["id"]:number(r,True) for r in rs},
            "always_yes":{r["id"]:"так" if r["language"]=="uk" else "yes" for r in rs},
            "always_no":{r["id"]:"ні" if r["language"]=="uk" else "no" for r in rs},
        }
        # Gold-dependent oracle isolates a possible scoring artefact; not an inference baseline.
        literal_oracle={r["id"]:r["answer"] if literal(r) else "" for r in rs}
        result[s]=dict(literal_oracle=summarize(rs,exact(rs,literal_oracle)),gold=summarize(rs,exact(rs,gold)),stale=summarize(rs,exact(rs,stale)),
            simulated_gold_to_stale=compare_predictions(rs,gold,stale),
            shortcuts={k:summarize(rs,exact(rs,p)) for k,p in pred.items()},
            gold_appears_in_context=sum(any(re.search(r"(?<!\w)"+re.escape(norm(a))+r"(?!\w)",norm(r["prompt"].split("\n")[0])) for a in r["accepted"]) for r in rs))
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--local-map",required=True);a=p.parse_args();rows=build()
    result=dict(rows=len(rows),groups=len({r["group_id"] for r in rows}),inverse_checks=check(rows),
        cross_split=compare(rows,rows,True),prior=compare(rows,prior_rows(a.local_map)),controls=controls(rows))
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
