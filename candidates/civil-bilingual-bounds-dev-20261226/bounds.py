"""Conservative dev-only semantic ambiguity envelope; never changes frozen grades."""
from pathlib import Path
from collections import Counter,defaultdict
from itertools import product
import argparse,hashlib,hmac,json,sys
ROOT=Path(__file__).resolve().parent
def verify_sources():
    for line in (ROOT/"SOURCES.tsv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        p,h=line.split("\t");b=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("source drift "+p)
verify_sources()
sys.path.insert(0,str(ROOT.parent/"civil-bilingual-pair-audit-20261226"))
from pair_audit import Panel,predictions,DIRS
STATUS=("exact","mapped_wrong","unmapped")
def state(panel,r,v):
    # Keep frozen exact grading. A finite known wrong concept cannot be
    # credited by an unresolved-output sensitivity analysis.
    if panel.exact(r,v):return "exact"
    return "mapped_wrong" if panel.atom(r,v) is not None else "unmapped"
def interval(status):
    if status not in STATUS:raise ValueError("unknown status")
    return (1,1) if status=="exact" else (0,0) if status=="mapped_wrong" else (0,1)
def pair_interval(u,e):
    a,b=interval(u);c,d=interval(e);return a*c,b*d
def diff_interval(before,after):return after[0]-before[1],after[1]-before[0]
def states(panel,pred):
    panel.check(pred);out={}
    for k,p in panel.pairs.items():
        out[k]={l:state(panel,r,pred[r["id"]]) for l,r in p.items()}
    return out
def summarize(rs):
    rs=list(rs);n=len(rs);counts={l:Counter(r[l] for r in rs) for l in ("uk","en")}
    both=[pair_interval(r["uk"],r["en"]) for r in rs]
    known=sum(r["uk"]!="unmapped" and r["en"]!="unmapped" for r in rs)
    return dict(pairs=n,adjudicable_both=known,unmapped_either=n-known,
                semantic_both_correct_interval=[sum(x[i] for x in both) for i in (0,1)],
                by_language={l:dict(rows=n,exact=c["exact"],mapped_wrong=c["mapped_wrong"],unmapped=c["unmapped"],
                                    mapped=c["exact"]+c["mapped_wrong"],possible_correct_interval=[c["exact"],c["exact"]+c["unmapped"]])
                             for l,c in counts.items()})
def report(panel,pred):
    s=states(panel,pred);groups=defaultdict(list);strata=defaultdict(list)
    for k,r in s.items():
        groups[k[0]].append(r);e=panel.pairs[k]["en"]
        for fld in ("operation","skill","task","variant","world","requirement"):
            if fld in e:strata[fld+":"+str(e[fld])].append(r)
    a=summarize(s.values());g={k:summarize(v) for k,v in sorted(groups.items())}
    return dict(panel=panel.name,split="dev",overall=a,groups=g,strata={k:summarize(v) for k,v in sorted(strata.items())},
                group_macro_both_correct_interval=[sum(v["semantic_both_correct_interval"][j]/v["pairs"] for v in g.values())/len(g) for j in (0,1)],
                caveat="Finite grammar partial-identification sensitivity envelope, not confidence interval or human truth. Exact/mapped-wrong fixed by frozen grammar; unmapped outputs can be correct or wrong. No official grade change.")
def compare(panel,before,after):
    b,a=states(panel,before),states(panel,after)
    ds=[diff_interval(pair_interval(b[k]["uk"],b[k]["en"]),pair_interval(a[k]["uk"],a[k]["en"])) for k in b]
    per=defaultdict(list)
    for k,d in zip(b,ds):per[k[0]].append(d)
    return dict(before=report(panel,before),after=report(panel,after),difference_both_correct_interval=[sum(d[i] for d in ds) for i in (0,1)],
                per_group_difference_interval={g:[sum(d[i] for d in ds) for i in (0,1)] for g,ds in sorted(per.items())},
                note="Paired possible after-minus-before counts, allowing different unresolved truth by arm; no model or training causality claim.")
def serialize(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def sample_pairs(panel,before,after,key,cap):
    """Private owner manifest: all selected pairs contain both languages and arms.
    No raw answers or public prompt packets. Reuse #205 exact arm-blind wrapper
    for its supported quant-dev review; never publish this owner manifest.
    """
    if not isinstance(key,bytes) or len(key)!=32 or type(cap) is not int or cap<1:raise ValueError("private 32-byte key and positive cap required")
    b,a=states(panel,before),states(panel,after)
    # Bind sample to exact prediction contents (normalized ordering of records,
    # no text normalization). Every pair belongs to exactly one stratum.
    digest=hashlib.sha256(serialize([panel.name,before,after])).hexdigest()
    strata=defaultdict(list);out=[]
    for k in b:
        r=panel.pairs[k]["en"];family=str(r.get("operation",r.get("skill",r.get("task","unspecified"))))
        tag=(family,*[x[l] for x in (b[k],a[k]) for l in ("uk","en")])
        strata[tag].append(k)
    for tag,ks in sorted(strata.items()):
        # HMAC keyed draw without replacement, no reviewer judgment influences choice.
        ordered=sorted(ks,key=lambda k:hmac.new(key,serialize([digest,tag,k]),hashlib.sha256).digest())
        chosen=ordered[:cap]
        out.append(dict(stratum=list(tag),population_pairs=len(ks),sample_pairs=len(chosen),
                         inclusion_fraction=len(chosen)/len(ks),
                         selected=[dict(uk=panel.pairs[k]["uk"]["id"],en=panel.pairs[k]["en"]["id"],group=k[0]) for k in chosen]))
    return dict(panel=panel.name,split="dev",prediction_content_sha256=digest,population_pairs=len(b),sample_pairs=sum(x["sample_pairs"] for x in out),cap=cap,
                strata=out,private_owner_manifest=True,notes="Stratified cap per family and paired before/after status; both languages and both arms required. HMAC draw bound to input. Descriptive sample; not population truth or authenticated human independence.")
def select_packet(manifest,packet,key):
    """Recompute the selected quant pairs from the complete owner raw packet."""
    if manifest.get("panel")!="quant":raise ValueError("existing manual rubric only supports quant dev")
    import blind
    # #205 calls #202 exact prompt/record/stop validation.
    indexed=blind.old.index_packet(packet)
    panel=Panel("quant")
    pred={a:{i:r["output"] for (arm,i),r in indexed.items() if arm==a} for a in ("before","after")}
    for a in pred:panel.check(pred[a])
    expected=sample_pairs(panel,pred["before"],pred["after"],key,manifest["cap"])
    if expected!=manifest:raise ValueError("manifest does not match complete raw packet and private draw")
    chosen={pair[l] for x in manifest["strata"] for pair in x["selected"] for l in ("uk","en")}
    return [r for (arm,i),r in indexed.items() if i in chosen]
def rating_summary(manifest,reconciliation):
    """Summarize #205 reconciliation, only quant-dev original rubric supported."""
    if manifest.get("panel")!="quant":raise ValueError("existing manual rubric only supports quant dev")
    expected={}
    for s in manifest["strata"]:
        tag=tuple(s["stratum"])
        if len(s["selected"])!=s["sample_pairs"] or not 0<s["sample_pairs"]<=s["population_pairs"]:raise ValueError("sample manifest count")
        for pair in s["selected"]:
            for l in ("uk","en"):
                for arm in ("before","after"):
                    k=(arm,pair[l])
                    if k in expected:raise ValueError("duplicate sample ID")
                    expected[k]=(l,tag)
    if len(expected)!=4*manifest["sample_pairs"]:raise ValueError("sample count")
    got={};stats=defaultdict(Counter);by=defaultdict(Counter)
    fields=("answer_status","explanation_status","consistency")
    for r in reconciliation["records"]:
        k=(r["arm"],r["id"])
        if k not in expected or k in got:raise ValueError("foreign or duplicate reconciled ID")
        got[k]=r;l,tag=expected[k]
        if any(set(r[f])!=set(fields) for f in ("first","second")):raise ValueError("rating schema")
        different=any(r["first"][f]!=r["second"][f] for f in fields)
        unresolved=any(r[x][f]=="cannot_determine" for x in ("first","second") for f in fields)
        for c in (stats[l],by[(l,*tag)]):
            c["rows"]+=1;c["disagreement"]+=different;c["unresolved_either"]+=unresolved
            for f in fields:c[f+"_disagreement"]+=r["first"][f]!=r["second"][f]
    if set(got)!=set(expected):raise ValueError("incomplete review coverage")
    return dict(by_language={k:dict(v) for k,v in sorted(stats.items())},
                strata=[dict(stratum=list(k),**dict(v)) for k,v in sorted(by.items())],
                sampling_fractions=[{k:s[k] for k in ("stratum","population_pairs","sample_pairs","inclusion_fraction")} for s in manifest["strata"]],
                note="Descriptive only; caller-supplied reconciled records, no authentication of human identity or accuracy, no automatic refinement of frozen grades or bounds.")
def main():
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest="op",required=True)
    q=sub.add_parser("score");q.add_argument("panel",choices=DIRS);q.add_argument("before");q.add_argument("--after")
    q=sub.add_parser("sample");q.add_argument("panel",choices=DIRS);q.add_argument("before");q.add_argument("after");q.add_argument("key");q.add_argument("--cap",type=int,required=True);q.add_argument("output")
    q=sub.add_parser("ratings");q.add_argument("manifest");q.add_argument("reconciliation")
    q=sub.add_parser("prepare");q.add_argument("manifest");q.add_argument("source");q.add_argument("key");q.add_argument("output")
    args=a.parse_args()
    if args.op=="prepare":
        import os
        from pair_audit import read_lines
        chosen=select_packet(json.loads(Path(args.manifest).read_text()),read_lines(args.source),Path(args.key).read_bytes())
        fd=os.open(args.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            for r in chosen:f.write(json.dumps(r,ensure_ascii=False)+"\n")
        return
    if args.op=="ratings":
        out=rating_summary(*[json.loads(Path(getattr(args,n)).read_text()) for n in ("manifest","reconciliation")])
    else:
        p=Panel(args.panel);b=predictions(args.before)
        if args.op=="sample":
            # Refuse overwrite; owner keeps key, manifest and raw predictions private.
            import os
            out=sample_pairs(p,b,predictions(args.after),Path(args.key).read_bytes(),args.cap)
            fd=os.open(args.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(out,f,ensure_ascii=False,indent=2)
            return
        out=compare(p,b,predictions(args.after)) if args.after else report(p,b)
    print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
if __name__=="__main__":main()
