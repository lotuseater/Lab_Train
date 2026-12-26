"""Civil UK/EN conditional evidence with independent cue counterfactuals."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,re,unicodedata

ROOT=Path(__file__).resolve().parent
LABELS=("supported","refuted","unknown","conflicting")
SPLITS=("train","dev","test")
LANGS=("uk","en")
SIGNS=("p","n","u")

def load():
    result={}
    for line in (ROOT/"stories.tsv").read_text().splitlines():
        if line.startswith("#"):continue
        g,s,l,*f=line.split("|")
        if (g,l) in result:raise ValueError("duplicate story")
        result[g,l]=(s,f)
    return result

def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def uppercase(s):return s[0].upper()+s[1:]

def source(sign,direction):
    if direction==0 and sign=="p":return "p"
    if direction==1 and sign=="n":return "n"
    return "u"

def gold(direction,a,b):
    derived=source(a,direction)
    p=[r for r,v in zip(("A","B"),(derived,b)) if v=="p"]
    n=[r for r,v in zip(("A","B"),(derived,b)) if v=="n"]
    return ("conflicting" if p and n else "supported" if p else "refuted" if n else "unknown"),p,n

def rule(f,direction,syntax):
    a,b=f[3],f[5]
    if direction:a,b=b,a
    return uppercase(f[9+syntax].format(a=a,b=b))

def report(f,root,sign,style,lang):
    actor=f[1+root]
    if sign=="u":
        msg=f[14+style]+f[7+root]
    else:
        fact=f[3+2*root+(sign=="n")]
        msg=f[12+style]+fact+"."
    return actor+": "+msg

def render(f,language,direction,a,b,syntax,style,order):
    reports=[report(f,0,a,style,language),report(f,1,b,style,language)]
    if order:reports.reverse()
    instruction=f[16]
    return "\n".join([f[0],rule(f,direction,syntax),*reports,instruction,f[11]])

def response(f,lang,direction,a,b,label,p,n):
    names=dict(zip("AB",f[1:3]))
    lst=lambda roots:", ".join(names[r] for r in roots) or ("немає" if lang=="uk" else "none")
    if lang=="uk":
        labels=dict(zip(LABELS,("Підтверджено свідченнями","Спростовано свідченнями","Невідомо","Суперечливі свідчення")))
        expl=("Повідомлення про іншу ознаку дає підтвердження за прямим правилом." if source(a,direction)=="p" else
              "Повідомлення про іншу ознаку дає спростування за контрапозицією правила." if source(a,direction)=="n" else
              "Повідомлення про іншу ознаку не дає висновку щодо запитаної ознаки за цим правилом.")
        return f"{labels[label]}. За: {len(p)} ({lst(p)}); проти: {len(n)} ({lst(n)}). {expl} Інше повідомлення стосується безпосередньо запитаної ознаки."
    labels=dict(zip(LABELS,("Supported by evidence","Refuted by evidence","Unknown","Conflicting evidence")))
    expl=("The report on the other property supports the claim by the forward rule." if source(a,direction)=="p" else
          "The report on the other property refutes the claim by contraposition." if source(a,direction)=="n" else
          "The report on the other property does not establish the queried property under this rule.")
    return f"{labels[label]}. For: {len(p)} ({lst(p)}); against: {len(n)} ({lst(n)}). {expl} The remaining report is about the queried property itself."

def build():
    rows=[]
    for (g,lang),(split,f) in load().items():
        for direction,a,b,syntax,style,order in product(range(2),SIGNS,SIGNS,range(2),range(2),range(2)):
            world=f"cecc26-{g}-{direction}{a}{b}"
            label,p,n=gold(direction,a,b)
            rows.append(dict(id=f"{world}-{lang}-{syntax}{style}{order}",group_id=g,case_id=world,split=split,language=lang,
                direction=direction,syntax=syntax,style=style,order=order,first_sign=a,second_sign=b,
                label=label,support_count=len(p),against_count=len(n),support_roots=p,against_roots=n,
                prompt=render(f,lang,direction,a,b,syntax,style,order),
                response=response(f,lang,direction,a,b,label,p,n)))
    return rows

def write(rows):
    for split in SPLITS:
        with (ROOT/f"{split}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==split:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())
if __name__=="__main__":
    rows=build();write(rows);print(Counter(r["split"] for r in rows));print(Counter(r["label"] for r in rows))
