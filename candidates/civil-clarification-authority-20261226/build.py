"""Civil referent clarification authority; preserve joint alternatives."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,re,hashlib,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test");LANGS=("uk","en");SCOPES=("X","Y");REFS=("X","Y","U");POL=("p","n");SIGNS=("p","n","u");ROOTS=("A","B")
LABELS=("supported","refuted","unknown","conflicting")
LABEL_UK=dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення")))
INSTRUCTIONS={"uk":"A повідомляє висновок рівно про один із двох записів. Лише A може уточнити його прив'язку; C висловлює здогад, не нове свідчення. B окремо повідомляє про кожний запис. Невіднесений висновок A не можна одночасно зарахувати до обох записів. Вкажіть прив'язку A, гарантовано віднесені свідчення для обох записів і всі допустимі спільні варіанти (якщо A стосується першого чи другого); для кожного зазначте стан і джерела за та проти.",
"en":"A reports a finding about exactly one of the two entries. Only A can clarify its reference; C expresses a guess, not new evidence. B reports separately for each entry. Do not count A's unbound finding in both entries at once. Identify A's reference, definitely bound evidence for both entries, and all feasible joint alternatives (if A refers to the first or second); give the state and authors for and against for each."}
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def ngrams(s,n):
    w=words(s);return Counter(zip(*(w[i:] for i in range(n))))
def ident(k,*xs):return "cca26-"+k+"-"+hashlib.sha256("|".join(map(str,xs)).encode()).hexdigest()[:20]
def lines(p):return (l.split("|") for l in (ROOT/p).read_text().splitlines() if l and not l.startswith("#"))
def load():
    fs={}
    for i,s,l,a,b,u,c,y,n,q in lines("forms.psv"):
        if (i,l) in fs or s not in SPLITS or l not in LANGS or any(v.count("{who}")!=1 or v.count("{other}")!=1 for v in (c,y)):raise ValueError("form schema")
        fs[i,l]=dict(split=s,first=a,direct=b,unknown=u,guess=c,clarify=y,unresolved=n,query=q)
    ss={}
    for g,s,l,d,a,b,c,x,y,ctx,p,n,e in lines("stories.psv"):
        if (g,l) in ss or s not in SPLITS or l not in LANGS or d not in ("science","ethics") or p==n or x==y or len({a,b,c})!=3:raise ValueError("story schema")
        forms=tuple(sorted(i for (i,ll),f in fs.items() if ll==l and f["split"]==s))
        if len(forms)!=2:raise ValueError("two forms")
        ss[g,l]=dict(split=s,language=l,domain=d,names=dict(zip(("a","b","c"),(a,b,c))),codes=dict(zip(SCOPES,(x,y))),context=ctx,claims=dict(zip(POL,(p,n))),principle=e,forms=forms)
    for (g,l),s in ss.items():
        other=ss[g,LANGS[1-LANGS.index(l)]]
        if any(s[k]!=other[k] for k in ("split","domain","codes","forms")):raise ValueError("language mismatch")
    return ss,fs
def state(a,b):
    pos=[k for k,s in zip(ROOTS,(a,b)) if s=="p"];neg=[k for k,s in zip(ROOTS,(a,b)) if s=="n"]
    return dict(label="conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown",for_roots=pos,against_roots=neg)
def panel(a,bx,by,ref):
    return {k:state(a if ref==k else "u",b) for k,b in zip(SCOPES,(bx,by))}
def gold(a,bx,by,ref):
    feasible=SCOPES if ref=="U" else (ref,)
    return dict(scope=ref,certain=panel(a,bx,by,ref),alternatives={k:panel(a,bx,by,k) for k in feasible})
def vals(st):return dict(**st["names"],x=st["codes"]["X"],y=st["codes"]["Y"],p=st["claims"]["p"])
def first(st,f,sign):return f["first"].format(**vals(st),claim=st["claims"][sign])
def direct(st,f,scope,sign):
    return f["unknown" if sign=="u" else "direct"].format(**vals(st),code=st["codes"][scope],claim=st["claims"].get(sign,""))
def choice(st,f,key,scope):
    if scope=="U":
        if key!="clarify":raise ValueError("unknown guess")
        return f["unresolved"].format(**vals(st))
    return f[key].format(**vals(st),who=st["codes"][scope],other=st["codes"]["Y" if scope=="X" else "X"])
def render(st,f,a,bx,by,ref,guess):
    return "\n".join([st["context"].format(**vals(st)),f"X — {st['codes']['X']}; Y — {st['codes']['Y']}.",first(st,f,a),direct(st,f,"X",bx),direct(st,f,"Y",by),choice(st,f,"guess",guess),choice(st,f,"clarify",ref),f["query"].format(**vals(st)),INSTRUCTIONS[st["language"]]])
def answer(st,g):
    l=st["language"];names={"A":st["names"]["a"],"B":st["names"]["b"]}
    def panel_text(p):
        out=[]
        for k in SCOPES:
            s=p[k]
            def fmt(x):return ", ".join(names[r] for r in s[x]) or ("немає" if l=="uk" else "none")
            lab=LABEL_UK[s["label"]] if l=="uk" else s["label"]
            out.append(f"{st['codes'][k]}: {lab}; "+(f"за: {fmt('for_roots')}; проти: {fmt('against_roots')}" if l=="uk" else f"for: {fmt('for_roots')}; against: {fmt('against_roots')}"))
        return " | ".join(out)+"."
    ref=st["codes"].get(g["scope"],"не уточнено" if l=="uk" else "unresolved")
    head=f"Прив'язка A: {ref}. Гарантовано віднесені свідчення: " if l=="uk" else f"A's reference: {ref}. Definitely bound evidence: "
    out=[head+panel_text(g["certain"])]
    for k,p in g["alternatives"].items():out.append((f"Якщо A стосується {st['codes'][k]}: " if l=="uk" else f"If A refers to {st['codes'][k]}: ")+panel_text(p))
    return "\n".join([*out,st["principle"]])
def build():
    ss,fs=load();out=[]
    for (g,l),st in ss.items():
        for a,bx,by,ref,guess,style in product(POL,SIGNS,SIGNS,REFS,SCOPES,range(2)):
            fam=ident("family",g,a,bx,by);world=ident("world",fam,ref,guess);fid=st["forms"][style];f=fs[fid,l];m=gold(a,bx,by,ref)
            out.append(dict(id=ident("row",world,l,style),family_id=fam,world_id=world,group_id=g,split=st["split"],language=l,domain=st["domain"],form=fid,style=style,a_sign=a,b_signs=[bx,by],guess=guess,prompt=render(st,f,a,bx,by,ref,guess),response=answer(st,m),**m))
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
    rows=build();write(rows);print(Counter(r["split"] for r in rows),len({r["family_id"] for r in rows}),len({r["world_id"] for r in rows}))
