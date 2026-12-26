"""Civil aggregate scope and individual evidence; no group-based profiling."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,re,hashlib,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test")
LANGS=("uk","en")
SIGNS=("p","n","u")
COUNTS=(0,2,4)
SCOPES=("included","excluded")
LABELS=("supported","refuted","unknown","conflicting")
IMPLICATIONS=("positive","negative","undetermined")
ROOTS=("A","B","G")
INSTRUCTIONS={
 "uk":"Усі свідчення стосуються того самого запису й моменту. А, Б та Г — окремі автори перевірок; усі чотири записи в підрахунку перевірено, кожен однозначно позитивний або негативний. Укажіть включення особи, висновок із самого підрахунку, сукупний статус (підтверджено, спростовано, невідомо, суперечливі свідчення), авторів за і проти. Не рахуйте переказ або нерелевантну ознаку як доказ.",
 "en":"All reports concern the same record and time. A, B and G are distinct reviewers; all four entries in the tally were checked, each definitely positive or negative. Identify inclusion, tally-only implication, combined status (supported, refuted, unknown, conflicting evidence), and authors for and against. Do not count a relay or an irrelevant attribute as evidence."}
NAMES={
 "uk":dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення"))),
 "en":dict(zip(LABELS,("supported","refuted","unknown","conflicting evidence")))}
IMP={
 "uk":dict(zip(IMPLICATIONS,("позитивне значення запису","негативне значення запису","значення запису не встановлено"))),
 "en":dict(zip(IMPLICATIONS,("positive entry value","negative entry value","entry value undetermined")))}
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def load():
    out={}
    for line in (ROOT/"stories.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        g,s,l,d,ctx,person,a,b,G,attr0,attr1,ta,tb,ti,te,tr,p,n,u,q0,q1,principle=line.split("|")
        if (g,l) in out or s not in SPLITS or l not in LANGS or d not in ("science","ethics"):raise ValueError("schema")
        if len({person,a,b,G})!=4 or attr0==attr1 or ta==tb or ti==te or q0==q1 or len({p,n,u})!=3:raise ValueError("distinct")
        if any(x.count("{v}")!=1 for x in (ta,tb)) or any(x.count("{n}")!=1 for x in (ti,te,tr)):raise ValueError("slot")
        out[g,l]=dict(split=s,domain=d,context=ctx,person=person,authors=(a,b,G),attributes=(attr0,attr1),direct=(ta,tb),aggregate=(ti,te),relay=tr,clauses=dict(zip(SIGNS,(p,n,u))),questions=(q0,q1),principle=principle)
    for (g,l),f in out.items():
        z=out[g,LANGS[1-LANGS.index(l)]]
        if (f["split"],f["domain"])!=(z["split"],z["domain"]):raise ValueError("translation mismatch")
    return out
def tally_sign(count,scope):
    if count not in COUNTS or scope not in SCOPES:raise ValueError("aggregate")
    if scope=="excluded":return "u"
    return "p" if count==4 else "n" if count==0 else "u"
def evidence(a,b,count,scope):
    g=tally_sign(count,scope)
    p=[r for r,s in zip(ROOTS,(a,b,g)) if s=="p"]
    n=[r for r,s in zip(ROOTS,(a,b,g)) if s=="n"]
    label="conflicting" if p and n else "supported" if p else "refuted" if n else "unknown"
    return dict(scope=scope,aggregate_implication=dict(zip(SIGNS,IMPLICATIONS))[g],label=label,for_roots=p,against_roots=n)
def ident(kind,*xs):return "cai26-"+kind+"-"+hashlib.sha256("|".join(map(str,xs)).encode()).hexdigest()[:20]
def render(f,l,a,b,c,scope,attr,q):
    letters=("А","Б","Г") if l=="uk" else ROOTS
    mapping="; ".join(f"{k} — {x}" for k,x in zip(letters,f["authors"]))+"."
    return "\n".join([f["context"],f["attributes"][attr],mapping,
        f["direct"][0].format(v=f["clauses"][a]),f["direct"][1].format(v=f["clauses"][b]),
        f["aggregate"][SCOPES.index(scope)].format(n=c),f["relay"].format(n=c),f["questions"][q],INSTRUCTIONS[l]])
def response(f,l,gold):
    names=dict(zip(ROOTS,f["authors"]));roots=lambda v:", ".join(names[x] for x in v) or ("немає" if l=="uk" else "none")
    if l=="uk":
        inc="Особу включено" if gold["scope"]=="included" else "Особу не включено"
        lines=[f"{inc} до перевіреної четвірки. Сам підрахунок: {IMP[l][gold['aggregate_implication']]}.",
          f"{NAMES[l][gold['label']]}; за: {roots(gold['for_roots'])}; проти: {roots(gold['against_roots'])}."]
    else:
        inc="The person is included" if gold["scope"]=="included" else "The person is not included"
        lines=[f"{inc} in the checked set of four. Tally alone: {IMP[l][gold['aggregate_implication']]}.",
          f"{NAMES[l][gold['label']]}; for: {roots(gold['for_roots'])}; against: {roots(gold['against_roots'])}."]
    lines.append(f["principle"])
    return "\n".join(lines)
def build():
    rows=[]
    for (g,l),f in load().items():
        for a,b,c in product(SIGNS,SIGNS,COUNTS):
            family=ident("family",g,a,b,c)
            for scope,attr in product(SCOPES,range(2)):
                gold=evidence(a,b,c,scope);case=ident("case",family,scope,attr)
                for q in range(2):
                    rows.append(dict(id=ident("row",case,l,q),family_id=family,case_id=case,group_id=g,split=f["split"],domain=f["domain"],language=l,wording=q,attribute=attr,direct_signs=[a,b],aggregate_count=c,target=f["person"],authors=list(f["authors"]),prompt=render(f,l,a,b,c,scope,attr,q),response=response(f,l,gold),**gold))
    return rows
def write(rows):
    for s,l in product(SPLITS,LANGS):
        with (ROOT/f"{s}.{l}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==s and r["language"]==l:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())
def readrows(s):
    rows=[]
    for l in LANGS:
        with gzip.open(ROOT/f"{s}.{l}.jsonl.gz","rt",encoding="utf-8") as f:rows.extend(json.loads(x) for x in f)
    return rows
if __name__=="__main__":
    r=build();write(r);print(Counter(x["split"] for x in r),len({x["case_id"] for x in r}))
