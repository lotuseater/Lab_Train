"""Frozen, bounded answer normalization; original exact scorer remains untouched."""
import argparse,hashlib,json,re,random,statistics
from collections import defaultdict
from pathlib import Path
from build import ROOT,SPLITS,LANGS,load,norm
from score import exact,summarize,compare,load_split
from strata import annotations

NUMBER_GROUPS=frozenset(("seed-packets","market-baskets","ribbon-pieces","paint-jars","notebook-sheets","fruit-trays","soil-balance"))
CLOCK_GROUPS=frozenset(("tea-break","walk-library","parcel-collection","cake-cooling"))
PREFIX=re.compile(r"^(?:answer|відповідь)\s*:\s*",re.IGNORECASE)
ONES={
 "en":"zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),
 "uk":"нуль один два три чотири п'ять шість сім вісім дев'ять десять одинадцять дванадцять тринадцять чотирнадцять п'ятнадцять шістнадцять сімнадцять вісімнадцять дев'ятнадцять".split()}
TENS={
 "en":"twenty thirty forty fifty sixty seventy eighty ninety".split(),
 "uk":"двадцять тридцять сорок п'ятдесят шістдесят сімдесят вісімдесят дев'яносто".split()}
def number_words(n,l):
    if not 0<=n<100:raise ValueError("number outside frozen grammar")
    if n<20:return ONES[l][n]
    a=TENS[l][n//10-2];b=ONES[l][n%10]
    return a if n%10==0 else a+("-" if l=="en" else " ")+b
def number_dict(l):
    out={}
    for i in range(100):
        w=number_words(i,l);out[w]=i
        if l=="en":out[w.replace("-"," ")]=i
    if l=="uk":out.update({"одна":1,"одне":1,"дві":2})
    return out
NUM={l:number_dict(l) for l in LANGS}
def prep(s):
    return PREFIX.sub("",norm(s),count=1).strip()
def numeric(s,l):
    if re.fullmatch(r"[0-9]{1,3}(?:[.,]0+)?",s):
        # Decimal comma accepted only in Ukrainian; zero fractional part only.
        if "," in s and l!="uk":return None
        return int(re.split(r"[.,]",s)[0])
    return NUM[l].get(s)
def clock(s,l):
    s=re.sub(r"^(?:at )" if l=="en" else r"^(?:о |об )","",s,count=1)
    m=re.fullmatch(r"([0-9]{1,2})[:.]([0-9]{2})(?:\s*([ap])\.?m\.?)?",s)
    if not m:return None
    h,minute=int(m[1]),int(m[2]);meridiem=m[3]
    if minute>=60:return None
    if meridiem is not None:
        if l!="en" or not 1<=h<=12:return None
        h=h%12+(12 if meridiem=="p" else 0)
    elif h>=24:return None
    return h*60+minute
def verify_sources():
    for line in (ROOT/"NORMALIZATION-V1-SOURCES.tsv").read_text().splitlines():
        if line.startswith("#"):continue
        path,expected=line.split("\t");data=(ROOT/path).read_bytes()
        actual=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        if actual!=expected:raise ValueError(("frozen source mismatch",path))

def alias_map():
    stories=load();additional={}
    for line in (ROOT/"normalization-v1.psv").read_text().splitlines():
        if line.startswith("#") or not line:continue
        g,l,a,b=line.split("|")
        if (g,l) in additional:raise ValueError("duplicate alias line")
        additional[g,l]=tuple(x.split("~") if x else [] for x in (a,b))
    expected={k for k in stories if k[0] not in NUMBER_GROUPS|CLOCK_GROUPS}
    if set(additional)!=expected:raise ValueError("alias coverage")
    result={}
    for k,extra in additional.items():
        m={}
        for i,(original,new) in enumerate(zip(stories[k]["aliases"],extra)):
            for a in (*original,*new):
                n=norm(a)
                if not n or (n in m and m[n]!=i):raise ValueError("alias collision")
                m[n]=i
        result[k]=m
    return result

def canonical(row,answer,aliases):
    if not isinstance(answer,str):raise ValueError("answer must be string")
    s=prep(answer);g,l=row["group_id"],row["language"]
    if g in NUMBER_GROUPS:return numeric(s,l)
    if g in CLOCK_GROUPS:return clock(s,l)
    return aliases[g,l].get(s)

def normalized(rows,pred,complete=True):
    ids={r["id"] for r in rows}
    if len(ids)!=len(rows) or set(pred)-ids or (complete and set(pred)!=ids):raise ValueError("ID mismatch")
    if any(not isinstance(x,str) for x in pred.values()):raise ValueError("answer must be string")
    aliases=alias_map();result={}
    for r in rows:
        gold=canonical(r,r["answer"],aliases)
        if gold is None or any(canonical(r,a,aliases)!=gold for a in r["accepted"]):raise ValueError(("bad gold",r["id"]))
        result[r["id"]]=r["id"] in pred and canonical(r,pred[r["id"]],aliases)==gold
    return result

def predictions(path):
    def strict(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    out={}
    for line in Path(path).read_text().splitlines():
        r=json.loads(line,object_pairs_hook=strict);i=r["id"];a=r["answer"]
        if not isinstance(i,str) or not isinstance(a,str) or i in out:raise ValueError("bad prediction")
        out[i]=a
    return out

def normalized_compare(rows,before,after,bootstrap=5000):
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
    return dict(before=summarize(rows,b),after=summarize(rows,a),improved=sum(a[i] and not b[i] for i in b),regressed=sum(b[i] and not a[i] for i in b),unchanged=sum(b[i]==a[i] for i in b),
        group_deltas=deltas,group_macro_delta=statistics.mean(vs),group_count=len(vs),bootstrap_samples=bootstrap,group_bootstrap_95=[samples[int(.025*(bootstrap-1))],samples[int(.975*(bootstrap-1))]],
        stratified_group_delta={axis:{k:dict(groups=len(vals),macro_delta=statistics.mean(vals)) for k,vals in sorted(m.items())} for axis,m in sorted(sg.items())})

def dual(rows,before,after=None):
    verify_sources()
    if after is not None:return dict(strict=compare(rows,before,after),normalized=normalized_compare(rows,before,after))
    b=exact(rows,before);n=normalized(rows,before)
    if any(b[i] and not n[i] for i in b):raise ValueError("normalization rejected strict answer")
    return dict(strict=summarize(rows,b),normalized=summarize(rows,n),newly_accepted=sum(n[i] and not b[i] for i in b))

def format_view(row):
    """Optional versioned format hint only where shelf-label question 2 lacked one."""
    if row["group_id"]=="shelf-label" and row["question"]==1:
        hint=" Назвіть ємність коротко." if row["language"]=="uk" else " Give the container's name briefly."
        return dict(row,prompt=row["prompt"]+hint)
    return dict(row)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--split",choices=SPLITS,default="test");p.add_argument("--before");p.add_argument("--after");p.add_argument("--emit-format-inputs",action="store_true");a=p.parse_args()
    verify_sources();rows=load_split(a.split)
    if a.emit_format_inputs:
        if a.before or a.after:p.error("format inputs are a distinct prompt view, not a scoring operation")
        for r in rows:
            v=format_view(r);print(json.dumps({"id":v["id"],"prompt":v["prompt"]},ensure_ascii=False))
    else:
        if not a.before:p.error("--before is required for scoring")
        print(json.dumps(dual(rows,predictions(a.before),predictions(a.after) if a.after else None),sort_keys=True,indent=2))
