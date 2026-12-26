"""Versioned finite extensions to #183; strict and v1 retained verbatim."""
import argparse, hashlib, json, statistics, random
from collections import defaultdict
from pathlib import Path
from build import ROOT,SPLITS,norm
from score import exact,summarize,compare,load_split
from strata import annotations
import score_dual as v1

def verify_sources():
    v1.verify_sources()
    for line in (ROOT/"NORMALIZATION-V2-SOURCES.tsv").read_text().splitlines():
        if not line or line.startswith("#"): continue
        path,sha=line.split("\t")
        content=(ROOT/path).read_bytes()
        actual=hashlib.sha1(f"blob {len(content)}\0".encode()+content).hexdigest()
        if actual!=sha:raise ValueError(("frozen v2 source mismatch",path))

def extension_map():
    old=v1.alias_map();out=defaultdict(dict)
    for line in (ROOT/"normalization-v2.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        g,l,qs,base,changed,reason=line.split("|")
        if (g,l) not in old or not reason or len(qs.split(","))!=len(set(qs.split(","))):
            raise ValueError("unregistered group, duplicate question, or missing reason")
        for q in map(int,qs.split(",")):
            if q not in (0,1):raise ValueError("unknown question")
            key=(g,l,q)
            if key in out:raise ValueError("duplicate scope")
            m=out[key]
            for i,aliases in enumerate((base,changed)):
                for a in aliases.split("~") if aliases else ():
                    token=norm(a)
                    if not token or token in old[g,l] or token in m:raise ValueError(("duplicate/collision",key,token))
                    m[token]=i
    return dict(out)

def canonical(row,answer,old,extra):
    # No grammar or global stripping changes. No answer-conditioned correction.
    a=v1.canonical(row,answer,old)
    if a is not None:return a
    return extra.get((row["group_id"],row["language"],row["question"]),{}).get(v1.prep(answer))

def normalized(rows,pred,complete=True):
    ids={r["id"] for r in rows}
    if len(ids)!=len(rows) or set(pred)-ids or (complete and set(pred)!=ids):
        raise ValueError("ID mismatch")
    if any(not isinstance(x,str) for x in pred.values()):raise ValueError("answer must be string")
    old=v1.alias_map();extra=extension_map()
    out={}
    for r in rows:
        gold=canonical(r,r["answer"],old,extra)
        if gold is None or any(canonical(r,a,old,extra)!=gold for a in r["accepted"]):raise ValueError(("bad gold",r["id"]))
        out[r["id"]]=r["id"] in pred and canonical(r,pred[r["id"]],old,extra)==gold
    return out

def predictions(path):
    # Input schema stricter than frozen v1 reader; exact files have id + answer.
    def strict(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    out={}
    for line in Path(path).read_text().splitlines():
        if not line.strip():continue
        p=json.loads(line,object_pairs_hook=strict)
        if not isinstance(p,dict) or set(p)!={"id","answer"} or not isinstance(p["id"],str) or not isinstance(p["answer"],str) or p["id"] in out:
            raise ValueError("malformed prediction")
        out[p["id"]]=p["answer"]
    return out

def paired(rows,before,after,bootstrap=5000):
    b=normalized(rows,before);a=normalized(rows,after);g=defaultdict(list)
    for r in rows:
        i=r["id"];g[r["group_id"]].append(int(a[i])-int(b[i]))
    deltas={k:statistics.mean(v) for k,v in g.items()}
    ann=annotations();sg=defaultdict(lambda:defaultdict(list))
    for k,v in deltas.items():
        for axis in ("operation","answer_mode"):sg[axis][ann[k][axis]].append(v)
    if bootstrap<100:raise ValueError("need at least 100 resamples")
    rng=random.Random(20261226);vs=list(deltas.values())
    samples=sorted(statistics.mean(rng.choices(vs,k=len(vs))) for _ in range(bootstrap))
    return dict(before=summarize(rows,b),after=summarize(rows,a),
        improved=sum(a[i] and not b[i] for i in b),regressed=sum(b[i] and not a[i] for i in b),unchanged=sum(b[i]==a[i] for i in b),
        group_deltas=deltas,group_macro_delta=statistics.mean(vs),group_count=len(vs),bootstrap_samples=bootstrap,
        group_bootstrap_95=[samples[int(.025*(bootstrap-1))],samples[int(.975*(bootstrap-1))]],
        stratified_group_delta={axis:{k:dict(groups=len(vals),macro_delta=statistics.mean(vals)) for k,vals in sorted(m.items())} for axis,m in sorted(sg.items())})

def nesting(rows,answers):
    s=exact(rows,answers);a=v1.normalized(rows,answers);b=normalized(rows,answers)
    if any((s[i] and not a[i]) or (a[i] and not b[i]) for i in s):raise ValueError("acceptance not nested")
    return dict(strict=summarize(rows,s),v1=summarize(rows,a),v2=summarize(rows,b),
                recovered_by_v1=sum(a[i] and not s[i] for i in s),recovered_by_v2=sum(b[i] and not a[i] for i in s),
                v2_only_group={g:sum(b[r["id"]] and not a[r["id"]] for r in rows if r["group_id"]==g) for g in sorted({r["group_id"] for r in rows})})

def triple(rows,before,after=None):
    verify_sources()
    b=nesting(rows,before)
    if after is None:return b
    a=nesting(rows,after)
    return dict(strict=compare(rows,before,after),v1=v1.normalized_compare(rows,before,after),
                v2=paired(rows,before,after),before_acceptance=b,after_acceptance=a)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--split",choices=SPLITS,default="test");p.add_argument("--before",required=True);p.add_argument("--after");a=p.parse_args()
    rs=load_split(a.split)
    result=triple(rs,predictions(a.before),predictions(a.after) if a.after else None)
    result["dataset_sha256"]=hashlib.sha256((ROOT/f"{a.split}.jsonl.gz").read_bytes()).hexdigest()
    result["normalizer"]="v2 frozen finite local alias extension; original strict and v1 also reported"
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":main()
