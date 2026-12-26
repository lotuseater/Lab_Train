"""Civil source attribution corrections, not a probability model."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,re,unicodedata
ROOT=Path(__file__).resolve().parent
LABELS=("supported","refuted","unknown","conflicting")
SPLITS=("train","dev","test")
LANGS=("uk","en")
ALL_ROOTS="ABCD"
SIGNS="pnu"

def load():
    out={}
    for l in (ROOT/"stories.tsv").read_text().splitlines():
        if l.startswith("#"):continue
        g,s,lang,*f=l.split("|")
        if (g,lang) in out:raise ValueError("duplicate group")
        out[g,lang]=(s,f)
    return out
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def roots_for(n,signs,swap,late):
    m=dict(zip(ALL_ROOTS[:n],signs))
    if late:
        x,y=swap;m[x],m[y]=m[y],m[x]
    p=[k for k,v in m.items() if v=="p"];a=[k for k,v in m.items() if v=="n"]
    label="conflicting" if p and a else "supported" if p else "refuted" if a else "unknown"
    return label,p,a

def render(f,lang,signs,late):
    domain,n,swap,start,correction,end,context,p,neg,u,relay,amendment,question,principle=f
    x,y=swap
    if lang=="uk":
        initial=f"{start} — час надходження початкових записів:"
        rec=[f"Запис {i+1}, код автора {r}: {dict(zip(SIGNS,(p,neg,u)))[v]}" for i,(r,v) in enumerate(zip(ALL_ROOTS,signs))]
        extra=relay.format(x=x,y=y)
        amend=f"{correction} — виправлення реєстру: "+amendment.format(x=x,y=y)
        inst="Оцінюйте лише відомості, занесені до журналу не пізніше запитаного часу; виправлення авторства не робить нового спостереження. Назвіть статус свідчень, кількість і коди незалежних джерел за та проти."
    else:
        initial=f"{start} — initial records received:"
        rec=[f"Record {i+1}, author code {r}: {dict(zip(SIGNS,(p,neg,u)))[v]}" for i,(r,v) in enumerate(zip(ALL_ROOTS,signs))]
        extra=relay.format(x=x,y=y)
        amend=f"{correction} — register correction: "+amendment.format(x=x,y=y)
        inst="Use only information entered by the queried time; an attribution correction does not create a new observation. State the evidence status, counts and codes of independent sources for and against."
    return "\n".join([context,initial,*rec,extra,amend,question.format(t=end if late else start),inst])

def response(f,lang,label,p,n):
    lst=lambda xs:", ".join(xs) or ("немає" if lang=="uk" else "none")
    labels=dict(zip(LABELS,("Підтверджено свідченнями","Спростовано свідченнями","Невідомо","Суперечливі свідчення") if lang=="uk" else ("Supported by evidence","Refuted by evidence","Unknown","Conflicting evidence")))
    if lang=="uk":return f"{labels[label]}. За: {len(p)} ({lst(p)}); проти: {len(n)} ({lst(n)}). {f[-1]}"
    return f"{labels[label]}. For: {len(p)} ({lst(p)}); against: {len(n)} ({lst(n)}). {f[-1]}"

def build():
    rows=[]
    for (g,lang),(s,f) in load().items():
        n=int(f[1]);swap=f[2]
        for signs in product(SIGNS,repeat=n):
            case=f"cera26-{g}-{''.join(signs)}"
            for late in (False,True):
                label,p,a=roots_for(n,signs,swap,late)
                rows.append(dict(id=f"{case}-{lang}-{int(late)}",case_id=case,group_id=g,split=s,language=lang,
                    domain=f[0],nprimary=n,swap=swap,initial_signs=list(signs),cutoff=f[5] if late else f[3],late=late,
                    label=label,support_count=len(p),against_count=len(a),support_roots=p,against_roots=a,
                    prompt=render(f,lang,signs,late),response=response(f,lang,label,p,a)))
    return rows
def write(rows):
    for s in SPLITS:
        with (ROOT/f"{s}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==s:f.write((json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n").encode())
if __name__=="__main__":
    rows=build();write(rows);print(Counter(r["split"] for r in rows));print(Counter(r["label"] for r in rows))
