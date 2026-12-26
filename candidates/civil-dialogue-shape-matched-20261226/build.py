"""Shape-matched civilian dialogue evidence; deterministic, standard library."""
from collections import Counter,defaultdict
from pathlib import Path
from itertools import product
import gzip,json,unicodedata,re,string

ROOT=Path(__file__).resolve().parent
LABELS=("supported","refuted","unknown","conflicting")
LANGS=("uk","en")
SPLITS=("train","dev","test")
FORMS=("n","g","d")
PERMS=tuple(tuple((shift+step*i)%4 for i in range(4)) for step in (1,-1) for shift in range(4))

def load():
    d={}
    for line in (ROOT/"stories.tsv").read_text().splitlines():
        if line.startswith("#"):continue
        g,s,l,*f=line.split("|")
        if (g,l) in d:raise ValueError("duplicate")
        d[g,l]=(s,f)
    return d

def names(f):
    return [dict(zip(FORMS,(x.split("~") if "~" in x else [x]*3))) for x in f[1].split(";")]

def bindings(f,perm):
    ns=names(f)
    return {k+suffix:ns[perm[i]][form] for i,k in enumerate("abcd") for suffix,form in (("","n"),("_g","g"),("_d","d"))}

def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))

def gold(f,perm):
    # Query fixed entity index 0. Find the slot bound to it.
    k=perm.index(0);a,b=f[6].split()[k],f[7].split()[k]
    p=[root for root,sign in zip("AB",(a,b)) if sign=="p"]
    n=[root for root,sign in zip("AB",(a,b)) if sign=="n"]
    label="conflicting" if p and n else "supported" if p else "refuted" if n else "unknown"
    return label,p,n

def render(f,lang,perm,order):
    b=bindings(f,perm);q=bindings(f,(0,1,2,3))
    reports=[f[3]+": "+f[8].format(**b),f[4]+": "+f[9].format(**b)]
    if order:reports.reverse()
    ask=("Назвіть стан свідчень і числа незалежних джерел за та проти." if lang=="uk" else "State the evidence status and independent source counts for and against.")
    return "\n".join([f[2],*reports,f[5]+": "+f[10],f[11].format(**q)+" "+ask])

def response(f,lang,label,p,n):
    m={"A":f[3],"B":f[4]}
    lst=lambda xs:", ".join(m[k] for k in xs) or ("немає" if lang=="uk" else "none")
    if lang=="uk":
        status=dict(zip(LABELS,("Підтверджено свідченнями","Спростовано свідченнями","Невідомо","Суперечливі свідчення")))[label]
        return f"{status}. За: {len(p)} ({lst(p)}); проти: {len(n)} ({lst(n)}). Переказ не додає незалежного джерела. {f[12]}"
    status=dict(zip(LABELS,("Supported by evidence","Refuted by evidence","Unknown","Conflicting evidence")))[label]
    return f"{status}. For: {len(p)} ({lst(p)}); against: {len(n)} ({lst(n)}). The relay adds no independent source. {f[12]}"

def build():
    rows=[]
    for (g,l),(s,f) in load().items():
        for i,perm in enumerate(PERMS):
            label,p,n=gold(f,perm)
            case=f"cdsm26-{g}-{i}"
            for order in (0,1):
                rows.append(dict(id=f"{case}-{l}-{order}",case_id=case,group_id=g,language=l,split=s,domain=f[0],order=order,
                    binding=list(perm),label=label,support_roots=p,against_roots=n,support_count=len(p),against_count=len(n),
                    prompt=render(f,l,perm,order),response=response(f,l,label,p,n)))
    return rows
def write(rows):
    for s in SPLITS:
        with (ROOT/f"{s}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==s:f.write((json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n").encode())
if __name__=="__main__":
    rows=build();write(rows);print(Counter(r["split"] for r in rows));print(Counter(r["label"] for r in rows))
