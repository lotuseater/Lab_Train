"""Civil two-list membership/count/source binding with matched surface bags."""
from collections import Counter,defaultdict
from itertools import product,combinations
from pathlib import Path
import gzip,json,re,hashlib,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test");LANGS=("uk","en")
SIGNS=("p","n","u");COUNTS=(0,2,4);COUNT_PAIRS=tuple(combinations(COUNTS,2))
LISTS=("L","R");ROOTS=("A","B","C");AUDIT_ROOTS=("B","C")
LABELS=("supported","refuted","unknown","conflicting")
IMP=("positive","negative","undetermined")
INSTRUCTIONS={
 "uk":"Обидва списки повністю перевірені: кожен запис однозначно позитивний або негативний щодо запитаного факту. Повідомлення можуть суперечити одне одному; усі стосуються початкових записів. Визначте список потрібної особи, автора його перевірки, позитивний підрахунок, висновок із цього підрахунку окремо та сукупний стан свідчень (підтверджено, спростовано, невідомо, суперечливі свідчення) з авторами за і проти. Не рахуйте переказ окремим свідченням.",
 "en":"Both lists were fully checked: every entry is definitely positive or negative for the queried fact. Reports may disagree; all concern the original records. Identify the person's list, its audit author, its positive count, the implication of that tally alone, and the combined evidence state (supported, refuted, unknown, conflicting evidence) with authors for and against. Do not count a relay as separate evidence."}
STATUS={"uk":dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення"))),"en":dict(zip(LABELS,LABELS))}
IMPNAME={"uk":dict(zip(IMP,("позитивний висновок","негативний висновок","не визначає значення"))),"en":dict(zip(IMP,("positive finding","negative finding","undetermined")))}
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def ngrams(s,n):
    w=words(s);return Counter(zip(*(w[i:] for i in range(n))))
def load():
    out={}
    for line in (ROOT/"stories.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        g,s,l,d,t,f,a,b,c,x,y,ctx,mem,audit,count,direct,relay,p,n,u,q0,q1,principle=line.split("|")
        if (g,l) in out or s not in SPLITS or l not in LANGS or d not in ("science","ethics"):raise ValueError("schema")
        if len({t,f,a,b,c})!=5 or x==y or q0==q1 or len({p,n,u})!=3:raise ValueError("distinct")
        for tmp,slots in ((mem,("name","list")),(audit,("author","list")),(count,("author","count")),(direct,("v",))):
            if any(tmp.count("{"+k+"}")!=1 for k in slots):raise ValueError("template slots")
        out[g,l]=dict(split=s,domain=d,persons=(t,f),authors=(a,b,c),lists=(x,y),context=ctx,member=mem,audit=audit,count=count,direct=direct,relay=relay,clauses=dict(zip(SIGNS,(p,n,u))),questions=(q0,q1),principle=principle)
    for (g,l),f in out.items():
        z=out[g,LANGS[1-LANGS.index(l)]]
        if (f["split"],f["domain"],f["lists"])!=(z["split"],z["domain"],z["lists"]):raise ValueError("translation mismatch")
    return out
def mapped(a,pair,member_flip,audit_flip,count_flip):
    j=member_flip # target belongs to L if 0
    k=0 if member_flip==audit_flip else 1 # B checks target list iff same flip
    count=pair[k ^ count_flip]
    sign="p" if count==4 else "n" if count==0 else "u"
    root=AUDIT_ROOTS[k]
    p=[r for r,s in (("A",a),(root,sign)) if s=="p"]
    n=[r for r,s in (("A",a),(root,sign)) if s=="n"]
    return dict(relevant_list=LISTS[j],audit_root=root,relevant_count=count,aggregate_implication=dict(zip(SIGNS,IMP))[sign],label="conflicting" if p and n else "supported" if p else "refuted" if n else "unknown",for_roots=p,against_roots=n)
def ident(kind,*xs):return "clb26-"+kind+"-"+hashlib.sha256("|".join(map(str,xs)).encode()).hexdigest()[:20]
def render(f,l,a,pair,m,s,k,q):
    L=f["lists"];names=f["persons"];A=f["authors"]
    roots="; ".join(f"{r} — {n}" for r,n in zip(ROOTS,A))+"."
    codes=f"L — {L[0]}; R — {L[1]}."
    return "\n".join([f["context"],codes,roots,
       f["member"].format(name=names[0],list=L[m]),f["member"].format(name=names[1],list=L[1-m]),
       f["audit"].format(author=A[1],list=L[s]),f["audit"].format(author=A[2],list=L[1-s]),
       f["count"].format(author=A[1],count=pair[k]),f["count"].format(author=A[2],count=pair[1-k]),
       f["direct"].format(v=f["clauses"][a]),f["relay"],f["questions"][q],INSTRUCTIONS[l]])
def answer(f,l,g):
    names=dict(zip(ROOTS,f["authors"]));roots=lambda arr:", ".join(names[x] for x in arr) or ("немає" if l=="uk" else "none")
    code=f["lists"][LISTS.index(g["relevant_list"])];author=names[g["audit_root"]]
    if l=="uk":lines=[f"Потрібний список: {code}; автор перевірки: {author}; позитивних записів {g['relevant_count']} із 4. Сам підрахунок: {IMPNAME[l][g['aggregate_implication']]}.",f"{STATUS[l][g['label']]}; за: {roots(g['for_roots'])}; проти: {roots(g['against_roots'])}."]
    else:lines=[f"Relevant list: {code}; audit author: {author}; {g['relevant_count']} positive entries out of 4. Tally alone: {IMPNAME[l][g['aggregate_implication']]}.",f"{STATUS[l][g['label']]}; for: {roots(g['for_roots'])}; against: {roots(g['against_roots'])}."]
    lines.append(f["principle"]);return "\n".join(lines)
def build():
    rows=[]
    for (g,l),f in load().items():
        for a,pair in product(SIGNS,COUNT_PAIRS):
            family=ident("family",g,a,*pair)
            for m,s,k in product(range(2),repeat=3):
                gold=mapped(a,pair,m,s,k);case=ident("case",family,m,s,k)
                for q in range(2):
                    rows.append(dict(id=ident("row",case,l,q),family_id=family,case_id=case,group_id=g,split=f["split"],domain=f["domain"],language=l,wording=q,flips=[m,s,k],direct_sign=a,count_pair=list(pair),target=f["persons"][0],authors=list(f["authors"]),lists=list(f["lists"]),prompt=render(f,l,a,pair,m,s,k,q),response=answer(f,l,gold),**gold))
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
    rows=build();write(rows);print(Counter(r["split"] for r in rows),len({r["case_id"] for r in rows}))
