"""Synthetic civilian record revisions; two independent fields and two roots."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import gzip, hashlib, json, re, unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test")
LANGS=("uk","en")
FIELDS=("X","Y")
SIGNS=("p","n","u")
MODES=("patch","replace")
LABELS=("supported","refuted","unknown","conflicting")
NAMES={
 "uk":dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення"))),
 "en":dict(zip(LABELS,("supported","refuted","unknown","conflicting evidence")))}
INSTRUCTIONS={
 "uk":"Усі висновки стосуються тієї самої вихідної ситуації; правка змінює звіт, а не описує нову подію. Після отримання всіх повідомлень для кожної графи визначте стан свідчень (підтверджено, спростовано, невідомо або суперечливі свідчення), незалежних авторів за і проти, обсяг правки та її цільову графу. Переказ не є новим незалежним свідченням.",
 "en":"All findings concern the same original situation; the revision changes the report, not an event. After all messages arrive, identify the evidence state (supported, refuted, unknown or conflicting evidence) for each field, the independent authors for and against, the scope of the revision and its target field. A copied report is not new independent evidence."}
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def load():
    out={}
    for line in (ROOT/"stories.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        g,s,d,l,ctx,a,b,x,y,ar,br,patch,replace,relay,xp,xn,xu,yp,yn,yu,q1,q2,principle=line.split("|")
        if (g,l) in out or s not in SPLITS or l not in LANGS or d not in ("science","ethics"):raise ValueError("group")
        if a==b or x==y or q1==q2 or patch==replace or len({xp,xn,xu})!=3 or len({yp,yn,yu})!=3:raise ValueError("distinct")
        if any(v.count("{x}")!=1 or v.count("{y}")!=1 for v in (ar,br,relay)):raise ValueError("report slot")
        if any(v.count("{target}")!=1 or v.count("{finding}")!=1 for v in (patch,replace)):raise ValueError("update slot")
        out[g,l]=dict(split=s,domain=d,context=ctx,authors=(a,b),fields=(x,y),reports=(ar,br,relay),updates=(patch,replace),clauses=(dict(zip(SIGNS,(xp,xn,xu))),dict(zip(SIGNS,(yp,yn,yu))),),questions=(q1,q2),principle=principle)
    for (g,l),f in out.items():
        z=out[g,LANGS[1-LANGS.index(l)]]
        if (f["split"],f["domain"])!=(z["split"],z["domain"]):raise ValueError("translation mismatch")
    return out
def state(a,b):
    p=[root for root,s in zip(("A","B"),(a,b)) if s=="p"]
    n=[root for root,s in zip(("A","B"),(a,b)) if s=="n"]
    return dict(label="conflicting" if p and n else "supported" if p else "refuted" if n else "unknown",for_roots=p,against_roots=n)
def revised(a,b,target,mode):
    i=FIELDS.index(target)
    after=list(a) if mode=="patch" else ["u","u"]
    after[i]="n" if a[i]=="p" else "p"
    return dict(mode=mode,target=target,**{k:state(after[j],b[j]) for j,k in enumerate(FIELDS)})
def answer(f,l,truth):
    names=dict(zip(("A","B"),f["authors"]))
    roots=lambda seq:", ".join(names[r] for r in seq) or ("немає" if l=="uk" else "none")
    lines=[]
    for k,name in zip(FIELDS,f["fields"]):
        z=truth[k]
        if l=="uk":lines.append(f"{name}: {NAMES[l][z['label']]}; за: {roots(z['for_roots'])}; проти: {roots(z['against_roots'])}.")
        else:lines.append(f"{name}: {NAMES[l][z['label']]}; for: {roots(z['for_roots'])}; against: {roots(z['against_roots'])}.")
    name=f["fields"][FIELDS.index(truth["target"])]
    if l=="uk":lines.append(("Обсяг правки: лише одна графа" if truth["mode"]=="patch" else "Обсяг правки: весь попередній звіт")+f"; цільова графа: {name}.")
    else:lines.append(("Revision scope: one field only" if truth["mode"]=="patch" else "Revision scope: the entire previous report")+f"; target field: {name}.")
    lines.append(f["principle"])
    return "\n".join(lines)
def ident(kind,*xs):return "cpr26-"+kind+"-"+hashlib.sha256("|".join(xs).encode()).hexdigest()[:20]
def render(f,l,a,b,target,mode,q):
    i=FIELDS.index(target);rev="n" if a[i]=="p" else "p"
    format_report=lambda tmp,sign:tmp.format(x=f["clauses"][0][sign[0]],y=f["clauses"][1][sign[1]])
    mapping=f"X — {f['fields'][0]}; Y — {f['fields'][1]}."
    return "\n".join([f["context"],mapping,format_report(f["reports"][0],a),format_report(f["reports"][1],b),
      f["updates"][MODES.index(mode)].format(target=f["fields"][i],finding=f["clauses"][i][rev]),
      format_report(f["reports"][2],a),f["questions"][q],INSTRUCTIONS[l]])
def build():
    rows=[]
    for (g,l),f in load().items():
        for a in (("p","n"),("n","p")):
            for b in product(SIGNS,repeat=2):
                family=ident("family",g,*a,*b)
                for target,mode in product(FIELDS,MODES):
                    truth=revised(a,b,target,mode);case=ident("case",family,target,mode)
                    for q in range(2):
                        rows.append(dict(id=ident("row",case,l,str(q)),family_id=family,case_id=case,group_id=g,split=f["split"],domain=f["domain"],language=l,wording=q,authors=list(f["authors"]),field_names=list(f["fields"]),a=list(a),b=list(b),prompt=render(f,l,a,b,target,mode,q),response=answer(f,l,truth),**truth))
    return rows
def write(rows):
    for s,l in product(SPLITS,LANGS):
        with (ROOT/f"{s}.{l}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==s and r["language"]==l:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())
def readrows(split):
    out=[]
    for l in LANGS:
        with gzip.open(ROOT/f"{split}.{l}.jsonl.gz","rt",encoding="utf-8") as f:out.extend(json.loads(s) for s in f)
    return out
if __name__=="__main__":
    rows=build();write(rows);print(Counter(r["split"] for r in rows),len({r["case_id"] for r in rows}))
