"""Civil directional relation/converse/passive semantic agreement across questions."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,re,hashlib,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test");LANGS=("uk","en");PARTS=("X","Y");DIRS=("XY","YX");SIGNS=("p","n","u");ROOTS=("A","B");VIEWS=("active","converse","passive")
LABELS=("supported","refuted","unknown","conflicting")
LABEL_UK=dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення")))
INSTRUCTIONS={"uk":"Назвіть напрям саме запитаного відношення (від учасника, який виконує дію, до її адресата), навіть якщо факт не встановлено. Активне, обернене й пасивне формулювання тієї самої дії позначають один напрям; зміна напряму — інше твердження. Дві протилежно спрямовані дії можуть відбутися незалежно. Враховуйте лише явно віднесені первинні повідомлення A і B; невстановлений висновок не є запереченням. Вкажіть стан свідчень та джерела за і проти.",
"en":"Identify the direction of the queried relation (from the participant performing the action to its recipient), even if the event is not established. Active, converse and passive phrasings of the same action denote one direction; reversing direction is a different assertion. Both oppositely directed actions could occur separately. Use only explicitly bound primary reports A and B; an unestablished finding is not a denial. Give the evidence status and sources for and against."}
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def ngrams(s,n):
    w=words(s);return Counter(zip(*(w[i:] for i in range(n))))
def ident(k,*xs):return "ccc26-"+k+"-"+hashlib.sha256("|".join(map(str,xs)).encode()).hexdigest()[:20]
def lines(p):return (l.split("|") for l in (ROOT/p).read_text().splitlines() if l and not l.startswith("#"))
def load():
    fs={}
    for s,l,p,n,u,q in lines("forms.psv"):
        if (s,l) in fs or s not in SPLITS or l not in LANGS or len({p,n,u})!=3:raise ValueError("form schema")
        fs[s,l]=dict(zip((*SIGNS,"query"),(p,n,u,q)))
    ss={}
    for g,s,l,d,rel,x,y,a,b,ctx,act,conv,pas,e in lines("stories.psv"):
        if (g,l) in ss or s not in SPLITS or l not in LANGS or d not in ("science","ethics") or len({act,conv,pas})!=3:raise ValueError("story schema")
        names={k:dict(zip(("n","g","d","a","i"),v.split("/"))) for k,v in zip(PARTS,(x,y))}
        if any(len(n)!=5 for n in names.values()) or len({a,b,names["X"]["n"],names["Y"]["n"]})!=4:raise ValueError("names")
        if any("{" not in v for v in (act,conv,pas)):raise ValueError("templates")
        # Fixed source paraphrase variety by group; across test each view occurs for a source.
        i=(int(g[1:])-1)%3;vf=(VIEWS[i],VIEWS[(i+1)%3])
        ss[g,l]=dict(split=s,language=l,domain=d,relation=rel,names=names,observers=dict(zip(ROOTS,(a,b))),context=ctx,claims=dict(zip(VIEWS,(act,conv,pas))),principle=e,report_views=vf)
    for (g,l),s in ss.items():
        other=ss[g,LANGS[1-LANGS.index(l)]]
        if any(s[k]!=other[k] for k in ("split","domain","relation","report_views")):raise ValueError("translation")
    return ss,fs
def claim(st,direction,view):
    v={prefix+k:n for prefix,x in zip(("f","t"),direction) for k,n in st["names"][x].items()}
    return st["claims"][view].format(**v)
def report(st,f,source,direction,sign):
    view=st["report_views"][ROOTS.index(source)]
    return f[sign].format(source=source,name=st["observers"][source],claim=claim(st,direction,view))
def question(st,f,direction,view):return f["query"].format(claim=claim(st,direction,view))
def render(st,f,da,sa,db,sb,qd,qv):
    names=st["names"];ctx=st["context"].format(xn=names["X"]["n"],yn=names["Y"]["n"])
    return "\n".join([ctx,f"X — {names['X']['n']}; Y — {names['Y']['n']}.",report(st,f,"A",da,sa),report(st,f,"B",db,sb),question(st,f,qd,qv),INSTRUCTIONS[st["language"]]])
def gold(da,sa,db,sb,qd):
    pos=[k for k,d,s in zip(ROOTS,(da,db),(sa,sb)) if d==qd and s=="p"]
    neg=[k for k,d,s in zip(ROOTS,(da,db),(sa,sb)) if d==qd and s=="n"]
    return dict(actor=qd[0],recipient=qd[1],label="conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown",for_roots=pos,against_roots=neg)
def answer(st,g):
    n=st["names"];o=st["observers"];l=st["language"];fr=n[g["actor"]]["n"];to=n[g["recipient"]]["n"]
    def fmt(k):return ", ".join(o[r] for r in g[k]) or ("немає" if l=="uk" else "none")
    if l=="uk":return f"Напрям запитаного відношення: від {n[g['actor']]['g']} до {n[g['recipient']]['g']}. Стан свідчень: {LABEL_UK[g['label']]}; за: {fmt('for_roots')}; проти: {fmt('against_roots')}.\n{st['principle']}"
    return f"Direction of the queried relation: from {fr} to {to}. Evidence status: {g['label']}; for: {fmt('for_roots')}; against: {fmt('against_roots')}.\n{st['principle']}"
def build():
    ss,fs=load();out=[]
    for (g,l),st in ss.items():
        f=fs[st["split"],l]
        for da,sa,db,sb,qd,qv in product(DIRS,SIGNS,DIRS,SIGNS,DIRS,VIEWS):
            world=ident("world",g,da,sa,db,sb);case=ident("case",world,qd);m=gold(da,sa,db,sb,qd)
            out.append(dict(id=ident("row",case,l,qv),world_id=world,case_id=case,group_id=g,split=st["split"],language=l,domain=st["domain"],relation=st["relation"],source_views=list(st["report_views"]),source_directions=[da,db],source_signs=[sa,sb],query_direction=qd,query_view=qv,prompt=render(st,f,da,sa,db,sb,qd,qv),response=answer(st,m),**m))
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
