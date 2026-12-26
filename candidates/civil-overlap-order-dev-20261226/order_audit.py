"""Dev-only order perturbations of #201, with independent truth-table strata."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import argparse,gzip,hashlib,json,re,sys,unicodedata

ROOT=Path(__file__).resolve().parent
SRC=ROOT.parent/"civil-overlap-quantifier-revision-20261226"
def verify_sources():
    for line in (ROOT/"SOURCES.tsv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        p,h=line.split("\t");data=(ROOT.parent.parent/p).read_bytes()
        if hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=h:
            raise ValueError("source drift: "+p)

verify_sources()
sys.path.insert(0,str(SRC))
import build
from inverse_check import inverse

VARIANTS=("original","reverse","chronological","reverse_chronological")
STRATA=("A_only","B_only","both","neither")
LANGS=("en","uk")
TIME=re.compile(r"\b\d\d:\d\d\b")

def oracle(a,b,c,t):
    # Independent explicit enumeration; None means remove the entire source.
    def compatible(q,n):
        return q is None or {"all":n==2,"none":n==0,"some":n>=1,"notall":n<2}[q]
    valid=[v for v in product((0,1),repeat=3) if compatible(a,v[0]+v[1]) and compatible(b,v[1]+v[2])
           and (c=="unknown" or v[1]==int(c=="yes"))]
    if not valid:return "inconsistent"
    vals={v[t] for v in valid}
    return "yes" if vals=={1} else "no" if vals=={0} else "unknown"

def requirement(r):
    a,b,c,t=r["current"],r["other"],r["direct"],r["target"]
    g=oracle(a,b,c,t)
    if g!=r["label"]:raise ValueError("source oracle mismatch")
    return (oracle(None,b,c,t)!=g,oracle(a,None,c,t)!=g)

def stratum(bits):
    return {(True,False):"A_only",(False,True):"B_only",(True,True):"both",(False,False):"neither"}[bits]

def get_time(line):
    found=TIME.findall(line)
    if len(found)!=1:raise ValueError("ambiguous timestamp")
    return found[0]

def load_dev():
    verify_sources();out=[]
    for lang in LANGS:
        with gzip.open(SRC/f"dev.{lang}.jsonl.gz","rt",encoding="utf-8") as f:
            rr=[json.loads(line) for line in f]
        if len(rr)!=576 or any(r["split"]!="dev" or r["language"]!=lang for r in rr):raise ValueError("wrong dev file")
        out+=rr
    if len({r["id"] for r in out})!=1152 or len({r["group_id"] for r in out})!=4:raise ValueError("dev ID/group mismatch")
    return out

def variants(r):
    lines=r["prompt"].split("\n")
    if len(lines)!=8:raise ValueError("unexpected source form")
    reports=lines[2:7]
    if set(map(get_time,reports))!={"09:00","10:00","10:15","11:00","11:10"}:raise ValueError("timeline mismatch")
    original=tuple(reports);chron=tuple(sorted(reports,key=get_time))
    forms=(original,original[::-1],chron,chron[::-1])
    if len(set(forms))!=4:raise ValueError("duplicate order variant")
    old=inverse(r["prompt"])
    if old!=(r["label"],r["world_mask"],build.COMP[r["current"]],r["current"],r["other"],r["direct"],r["target"]):
        raise ValueError("original rendered oracle mismatch")
    bits=requirement(r)
    for k,form in zip(VARIANTS,forms):
        prompt="\n".join([*lines[:2],*form,lines[-1]])
        if (len(prompt.encode())!=len(r["prompt"].encode()) or Counter(prompt.split())!=Counter(r["prompt"].split())
            or Counter(form)!=Counter(original) or inverse(prompt)!=old):raise ValueError("order variant changed semantics")
        yield dict(**{k:v for k,v in r.items() if k!="id" and k!="prompt"},id="coqr-order-dev-"+hashlib.sha256((r["id"]+"|order="+k).encode()).hexdigest(),
                   prompt=prompt,source_id=r["id"],variant=k,requirement=stratum(bits),eval_only=True)

def rows():
    rs=[v for r in load_dev() for v in variants(r)]
    if len(rs)!=4608 or len({r["id"] for r in rs})!=4608 or len({r["prompt"] for r in rs})!=4608:
        raise ValueError("nonunique order panel")
    return rs

def canonical(r,value):
    if not isinstance(value,str):return None
    v=unicodedata.normalize("NFC",value).strip().casefold()
    return next((k for k,x in build.LABELS[r["language"]].items() if v==x),None)

def key(r):
    return (r["group_id"],r["language"],r["current"],r["other"],r["direct"],r["target"],r["variant"])

def score(rs,pred):
    if len(rs)!=4608 or set(pred)!={r["id"] for r in rs}:raise ValueError("complete exact order-panel IDs required")
    if any(not isinstance(v,str) for v in pred.values()):raise ValueError("nontext prediction")
    index={key(r):r for r in rs}
    if len(index)!=4608:raise ValueError("duplicate world key")
    got={r["id"]:canonical(r,pred[r["id"]]) for r in rs}
    correct={r["id"]:got[r["id"]]==r["label"] for r in rs}
    stats=defaultdict(lambda:[0,0]);group=defaultdict(lambda:[0,0])
    def add(k,ok):stats[k][0]+=int(ok);stats[k][1]+=1
    def all_ok(m):return all(correct[x["id"]] for x in m)
    def agreement(m):
        values=[got[x["id"]] for x in m]
        return None not in values and len(set(values))==1
    def union_stratum(m):
        # Disjoint pair strata: union of the endpoint requirement bits.
        bits=[requirement(x) for x in m]
        return stratum(tuple(any(x[i] for x in bits) for i in (0,1)))
    for r in rs:
        g,l,a,b,c,t,v=key(r);ok=correct[r["id"]]
        add("rows",ok);add("order:"+v,ok);add("language:"+l,ok);add("order_language:"+v+":"+l,ok)
        add("stratum:"+r["requirement"],ok);add("order_stratum:"+v+":"+r["requirement"],ok)
        add("label_stratum:"+r["requirement"]+":"+r["label"],ok)
        add("invalid",got[r["id"]] is None)
        group[g][0]+=ok;group[g][1]+=1
        for src,q,twin in (("A",a,index[g,l,build.COMP[a],b,c,t,v]),("B",b,index[g,l,a,build.COMP[b],c,t,v])):
            if q<build.COMP[q]:
                change=r["label"]!=twin["label"]
                kind=src+("_changed_pair" if change else "_invariant_pair")
                add(kind,all_ok((r,twin)))
                add(kind+":"+v,all_ok((r,twin)))
                add(kind+":stratum:"+union_stratum((r,twin)),all_ok((r,twin)))
                if v=="original":
                    ta,tb=(build.COMP[a],b) if src=="A" else (a,build.COMP[b])
                    joint=[index[g,l,x,y,c,t,o] for x,y in ((a,b),(ta,tb)) for o in VARIANTS]
                    add(kind+"_all_orders",all_ok(joint))
        if a<build.COMP[a] and b<build.COMP[b]:
            quartet=[index[g,l,x,y,c,t,v] for x,y in product((a,build.COMP[a]),(b,build.COMP[b]))]
            add("AB_quartet",all_ok(quartet))
            # Both axes have a changed edge somewhere in the 2x2 quartet.
            z=[x["label"] for x in quartet]
            if (z[0]!=z[2] or z[1]!=z[3]) and (z[0]!=z[1] or z[2]!=z[3]):
                add("AB_joint_changing_quartet",all_ok(quartet))
        if l=="uk":
            teammate=index[g,"en",a,b,c,t,v]
            add("bilingual_agreement",agreement((r,teammate)))
            add("bilingual_both_correct",all_ok((r,teammate)))
            add("bilingual_agreement:"+r["requirement"],agreement((r,teammate)))
            add("bilingual_both_correct:"+r["requirement"],all_ok((r,teammate)))
        if v=="original":
            family=[index[g,l,a,b,c,t,o] for o in VARIANTS]
            rev=family[1]
            add("reverse_agreement",agreement((r,rev)));add("reverse_both_correct",all_ok((r,rev)))
            add("all_order_agreement",agreement(family));add("all_order_correct",all_ok(family))
            add("all_order_agreement:"+r["requirement"],agreement(family))
            add("all_order_correct:"+r["requirement"],all_ok(family))
            add("original_correct_reverse_wrong",ok and not correct[rev["id"]])
            add("original_wrong_reverse_correct",not ok and correct[rev["id"]])
            if l=="uk":
                joint=family+[index[g,"en",a,b,c,t,o] for o in VARIANTS]
                add("two_languages_all_order_agreement",agreement(joint))
                add("two_languages_all_order_correct",all_ok(joint))
    return dict(counts=dict(sorted(stats.items())),by_group=dict(sorted(group.items())),groups=len(group),
                group_macro=sum(a/b for a,b in group.values())/len(group))

def read_predictions(path):
    out={}
    def strict(pairs):
        r={}
        for k,v in pairs:
            if k in r:raise ValueError("duplicate JSON key")
            r[k]=v
        return r
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict)
        if set(r)!={"id","answer"} or not isinstance(r["id"],str) or r["id"] in out:raise ValueError("bad prediction row")
        out[r["id"]]=r["answer"]
    return out

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="op",required=True)
    e=sub.add_parser("emit");e.add_argument("output")
    s=sub.add_parser("score");s.add_argument("predictions");a=p.parse_args();rs=rows()
    if a.op=="emit":
        # Only model-facing fields, not labels, source metadata or gold.
        with Path(a.output).open("x",encoding="utf-8") as f:
            for r in rs:f.write(json.dumps(dict(id=r["id"],prompt=r["prompt"]),ensure_ascii=False)+"\n")
    else:print(json.dumps(score(rs,read_predictions(a.predictions)),indent=2,sort_keys=True))
if __name__=="__main__":main()
