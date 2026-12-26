"""Report-act negation vs proposition negation, separate UK/EN candidate."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,re,hashlib,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test");LANGS=("uk","en")
SIGNS=("p","n","u");POL=("p","n");ROOTS=("A","B")
LABELS=("supported","refuted","unknown","conflicting")
INSTRUCTIONS={
"uk":"Визначте стан свідчень саме щодо запитаного твердження: підтверджено, спростовано, невідомо або суперечливі свідчення. Повідомлення A і B є окремими первинними повідомленнями; переказ нового джерела не додає. Невисловлене твердження не є твердженням протилежного. Вкажіть авторів за, проти та без висновку щодо цього питання.",
"en":"Determine the evidence status for the queried assertion: supported, refuted, unknown, or conflicting evidence. A and B are separate primary reports; the relay adds no new source. Leaving an assertion unexpressed does not assert its opposite. Identify authors for, against, and without a finding on this question."}
LABEL_UK=dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення")))
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def grams(s,n):
    w=words(s);return Counter(zip(*(w[i:] for i in range(n))))
def ident(kind,*args):return "crn26-"+kind+"-"+hashlib.sha256("|".join(map(str,args)).encode()).hexdigest()[:20]
def lines(path):return (l.split("|") for l in (ROOT/path).read_text().splitlines() if l and not l.startswith("#"))
def load():
    forms={}
    for i,s,l,order,yes,no in lines("forms.psv"):
        if (i,l) in forms or s not in SPLITS or l not in LANGS or order not in ("pn","np") or yes==no or yes.count("{c}")!=1 or no.count("{c}")!=1:raise ValueError("form schema")
        forms[i,l]=dict(split=s,order=order,yes=yes,no=no)
    stories={}
    for g,s,l,d,a,b,f,c,p,n,r,e in lines("stories.psv"):
        if (g,l) in stories or s not in SPLITS or l not in LANGS or d not in ("science","ethics") or p==n:raise ValueError("story schema")
        names=tuple(dict(zip(("nom","gen","ins"),v.split("/"))) for v in (a,b))
        fs=tuple(f.split(","))
        if any(set(v)!={"nom","gen","ins"} for v in names) or names[0]["nom"]==names[1]["nom"] or len(set(fs))!=2 or any(forms[i,l]["split"]!=s for i in fs):raise ValueError("source or form schema")
        stories[g,l]=dict(split=s,language=l,domain=d,names=names,forms=fs,context=c,claims=dict(zip(POL,(p,n))),relay=r,principle=e)
    for (g,l),f in stories.items():
        other=stories[g,LANGS[1-LANGS.index(l)]]
        if any(f[k]!=other[k] for k in ("split","domain","forms")):raise ValueError("bilingual mismatch")
    return stories,forms
def gold(a,b,q):
    signs=dict(zip(ROOTS,(a,b)));pos=[r for r in ROOTS if signs[r]==q];neg=[r for r in ROOTS if signs[r] in POL and signs[r]!=q];u=[r for r in ROOTS if signs[r]=="u"]
    return dict(label="conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown",for_roots=pos,against_roots=neg,unresolved_roots=u)
def report(st,form,r,sign):
    return r+": "+" ".join(form["yes" if sign==p else "no"].format(**st["names"][ROOTS.index(r)],c=st["claims"][p]) for p in form["order"])
def question(l,claim):
    return f"Запитане твердження: «{claim}»." if l=="uk" else f"Queried assertion: “{claim}”."
def render(st,form,a,b,q,order):
    l=st["language"];reports=[report(st,form,r,s) for r,s in zip(ROOTS,(a,b))]
    names="; ".join(f"{r} — {n['nom']}" for r,n in zip(ROOTS,st["names"]))+"."
    return "\n".join([st["context"],names,*reports[::(-1 if order else 1)],st["relay"],question(l,st["claims"][q]),INSTRUCTIONS[l]])
def answer(st,g):
    l=st["language"];names={r:n["nom"] for r,n in zip(ROOTS,st["names"])}
    def fmt(key):return ", ".join(names[r] for r in g[key]) or ("немає" if l=="uk" else "none")
    status=LABEL_UK[g["label"]] if l=="uk" else g["label"]
    if l=="uk":return f"{status}; за: {fmt('for_roots')}; проти: {fmt('against_roots')}; без висновку: {fmt('unresolved_roots')}.\n{st['principle']}"
    return f"{status}; for: {fmt('for_roots')}; against: {fmt('against_roots')}; without a finding: {fmt('unresolved_roots')}.\n{st['principle']}"
def build():
    stories,forms=load();out=[]
    for (g,l),st in stories.items():
        for a,b,q,style,order in product(SIGNS,SIGNS,POL,range(2),range(2)):
            world=ident("world",g,a,b);case=ident("case",world,q);fid=st["forms"][style];f=forms[fid,l];m=gold(a,b,q)
            out.append(dict(id=ident("row",case,l,style,order),world_id=world,case_id=case,group_id=g,split=st["split"],domain=st["domain"],language=l,form=fid,style=style,order=order,signs=[a,b],query_sign=q,prompt=render(st,f,a,b,q,order),response=answer(st,m),**m))
    return out
def write(rows):
    for s,l in product(SPLITS,LANGS):
        with (ROOT/f"{s}.{l}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==s and r["language"]==l:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())
def readrows(s):
    out=[]
    for l in LANGS:
        with gzip.open(ROOT/f"{s}.{l}.jsonl.gz","rt",encoding="utf-8") as f:out.extend(json.loads(line) for line in f)
    return out
if __name__=="__main__":
    rows=build();write(rows);print(Counter(r["split"] for r in rows),len({r["world_id"] for r in rows}),len({r["case_id"] for r in rows}))
