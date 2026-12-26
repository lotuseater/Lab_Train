"""Civil indirect-report ownership repair; update one layer, preserve the other."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,re,hashlib,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test");LANGS=("uk","en");POL=("p","n");SIGNS=("p","n","u");OWNERS=("A","C");ROOTS=("A","B")
LABELS=("supported","refuted","unknown","conflicting")
LABEL_UK=dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення")))
WITHDRAW={"uk":"Відкликаю попередній висновок у власному записі без нового висновку","en":"I withdraw the previous finding in my own entry without a new finding"}
INSTRUCTIONS={"uk":"A і B — автори первинних повідомлень, C лише переказує A, D копіює ранній переказ. Завірена редакція замінює тільки власний запис її автора: у C це приписаний A висновок, у A — його власний висновок. Відкликання залишає відповідний запис без висновку. Пізня копія не відновлює скасований запис. Порівняйте чинний переказ окремо з початковим та чинним висновками A; зазначте авторів первинних свідчень за і проти.",
"en":"A and B are primary reporters; C only retells A, and D copies the early retelling. An authenticated revision replaces only its author's own entry: for C it is the finding attributed to A, for A it is A's own finding. Withdrawal leaves that entry without a finding. The late copy does not restore a superseded version. Compare the active retelling separately with A's original and current findings; identify primary authors for and against."}
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def ngrams(s,n):
    w=words(s);return Counter(zip(*(w[i:] for i in range(n))))
def ident(k,*xs):return "rcr26-"+k+"-"+hashlib.sha256("|".join(map(str,xs)).encode()).hexdigest()[:20]
def lines(p):return (l.split("|") for l in (ROOT/p).read_text().splitlines() if l and not l.startswith("#"))
def load():
    fs={}
    for i,s,l,d,u,c,k,e,q in lines("forms.psv"):
        if (i,l) in fs or s not in SPLITS or l not in LANGS or e.count("{who}")!=1 or e.count("{other}")!=1 or e.count("{revision}")!=1:raise ValueError("form schema")
        fs[i,l]=dict(split=s,direct=d,unknown=u,relay=c,copy=k,edit=e,query=q)
    ss={}
    for g,s,l,d,a,b,c,k,ctx,p,n,e in lines("stories.psv"):
        if (g,l) in ss or s not in SPLITS or l not in LANGS or d not in ("science","ethics") or p==n:raise ValueError("story schema")
        names=tuple(dict(zip(("nom","gen"),v.split("/"))) for v in (a,b,c,k))
        if any(set(x)!={"nom","gen"} for x in names) or len({x["nom"] for x in names})!=4:raise ValueError("names")
        forms=tuple(sorted(i for (i,ll),v in fs.items() if ll==l and v["split"]==s))
        if len(forms)!=2:raise ValueError("two forms")
        ss[g,l]=dict(split=s,language=l,domain=d,names=names,context=ctx,claims=dict(zip(POL,(p,n))),principle=e,forms=forms)
    for (g,l),s in ss.items():
        other=ss[g,LANGS[1-LANGS.index(l)]]
        if any(s[k]!=other[k] for k in ("split","domain","forms")):raise ValueError("bilingual mismatch")
    return ss,fs
def relation(c,a):
    if c=="u":return "withdrawn"
    if a=="u":return "no_current_finding"
    return "matches" if c==a else "opposes"
def gold(a,b,c,revision,owner):
    an=revision if owner=="A" else a
    cn=revision if owner=="C" else c
    pos=[k for k,s in zip(ROOTS,(an,b)) if s=="p"];neg=[k for k,s in zip(ROOTS,(an,b)) if s=="n"]
    return dict(owner=owner,current_A=an,current_C=cn,quote_original=relation(cn,a),quote_current=relation(cn,an),
                label="conflicting" if pos and neg else "supported" if pos else "refuted" if neg else "unknown",for_roots=pos,against_roots=neg)
def vals(st):
    return {r.lower()+k:v for r,n in zip(("A","B","C","D"),st["names"]) for k,v in n.items()}
def direct(st,f,code,sign):
    n=st["names"][ROOTS.index(code)]
    return f["unknown" if sign=="u" else "direct"].format(**n,code=code,claim=st["claims"].get(sign,""))
def relay(st,f,c):
    return f["relay"].format(**vals(st),claim=st["claims"][c])
def copy(st,f,c):
    return f["copy"].format(**vals(st),claim=st["claims"][c])
def edit(st,f,fid,owner,revision):
    # These two Ukrainian constructions require genitive names; other forms use nominative.
    k="gen" if st["language"]=="uk" and fid in ("d1","e1") else "nom"
    n=dict(zip(("A","B","C","D"),st["names"]));other="C" if owner=="A" else "A"
    name=lambda r:f"{n[r][k]} ({r})"
    return f["edit"].format(who=name(owner),other=name(other),revision=st["claims"].get(revision,WITHDRAW[st["language"]]))
def render(st,f,fid,a,b,c,revision,owner):
    mapping="; ".join(f"{r} — {n['nom']}" for r,n in zip(("A","B","C","D"),st["names"]))+"."
    return "\n".join([st["context"],mapping,direct(st,f,"A",a),direct(st,f,"B",b),relay(st,f,c),edit(st,f,fid,owner,revision),copy(st,f,c),f["query"].format(p=st["claims"]["p"]),INSTRUCTIONS[st["language"]]])
def answer(st,g):
    l=st["language"];n=dict(zip(("A","B","C","D"),st["names"]))
    claim=lambda s:st["claims"].get(s,"без чинного висновку" if l=="uk" else "no active finding")
    fmt=lambda k:", ".join(n[r]["nom"] for r in g[k]) or ("немає" if l=="uk" else "none")
    rel_uk={"matches":"збігається","opposes":"має протилежний зміст","withdrawn":"переказ відкликано","no_current_finding":"у першоджерелі немає чинного висновку"}
    rel_en={"matches":"matches","opposes":"opposes","withdrawn":"retelling withdrawn","no_current_finding":"no active primary finding"}
    label=LABEL_UK[g["label"]] if l=="uk" else g["label"]
    if l=="uk":return f"Автор редакції: {n[g['owner']]['nom']}. Чинний висновок A: {claim(g['current_A'])}. Чинний переказ C: {claim(g['current_C'])}. Відповідність початковому A: {rel_uk[g['quote_original']]}; чинному A: {rel_uk[g['quote_current']]}.\n{label}; за: {fmt('for_roots')}; проти: {fmt('against_roots')}. {st['principle']}"
    return f"Revision author: {n[g['owner']]['nom']}. Active A finding: {claim(g['current_A'])}. Active C retelling: {claim(g['current_C'])}. Relation to original A: {rel_en[g['quote_original']]}; to current A: {rel_en[g['quote_current']]}.\n{label}; for: {fmt('for_roots')}; against: {fmt('against_roots')}. {st['principle']}"
def build():
    ss,fs=load();out=[]
    for (g,l),st in ss.items():
        for a,b,c,rev,own,style in product(POL,SIGNS,POL,SIGNS,OWNERS,range(2)):
            fam=ident("family",g,a,b,c,rev);world=ident("world",fam,own);fid=st["forms"][style];m=gold(a,b,c,rev,own)
            out.append(dict(id=ident("row",world,l,style),family_id=fam,world_id=world,group_id=g,split=st["split"],language=l,domain=st["domain"],form=fid,style=style,initial_A=a,initial_B=b,initial_C=c,revision=rev,prompt=render(st,fs[fid,l],fid,a,b,c,rev,own),response=answer(st,m),**m))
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
