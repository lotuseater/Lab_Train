"""Civil ambiguity of query scope vs state of evidence; independent candidate."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,hashlib,re,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test")
LANGS=("uk","en")
LABELS=("supported","refuted","unknown","conflicting")
SIGNS=("p","n","u")
QUERIES=("ambiguous","first","second")
NAMES={"uk":dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення"))),
       "en":dict(zip(LABELS,("supported","refuted","unknown","conflicting evidence")))}
OPTIONS={"supported":(("p","p"),("p","u"),("u","p")),"refuted":(("n","n"),("n","u"),("u","n")),
         "unknown":(("u","u"),),"conflicting":(("p","n"),("n","p"))}
INSTRUCTIONS={
"uk":"Оцініть стан саме наведених свідчень: підтверджено, спростовано, невідомо (немає відповідного спостереження) або суперечливі свідчення (незалежні повідомлення за і проти). Якщо запит може означати обидва предмети, зазначте стан для кожного та чи збігаються висновки; не підмінюйте неоднозначність предмета відсутністю свідчень. Переказ не є окремим спостереженням.",
"en":"Assess only the supplied evidence: supported, refuted, unknown (no relevant observation), or conflicting evidence (independent reports for and against). If the question could refer to both subjects, give the status for each and whether the conclusions agree; do not confuse ambiguous reference with absent evidence. A relay is not a separate observation."
}
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def load():
    out={}
    for line in (ROOT/"stories.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        g,s,d,l,ctx,sc1,sc2,w1,w2,relay,*tail=line.split("|")
        if (g,l) in out or s not in SPLITS or l not in LANGS or d not in ("science","ethics"):raise ValueError("invalid group")
        p1,n1,u1,p2,n2,u2,qv,q1,q2,principle=tail
        for w in (w1,w2):
            if w.count("{a}")!=1 or w.count("{b}")!=1:raise ValueError("witness template")
        if sc1==sc2 or len({p1,n1,u1})!=3 or len({p2,n2,u2})!=3 or len({qv,q1,q2})!=3:raise ValueError("scope or phrase")
        out[g,l]=dict(split=s,domain=d,context=ctx,scopes=(sc1,sc2),witnesses=(w1,w2),relay=relay,
                      clauses=(dict(zip(SIGNS,(p1,n1,u1))),dict(zip(SIGNS,(p2,n2,u2)))),questions=(qv,q1,q2),principle=principle)
    for (g,l),f in out.items():
        h=out[g,LANGS[1-LANGS.index(l)]]
        if (f["split"],f["domain"])!=(h["split"],h["domain"]):raise ValueError("translation split mismatch")
    return out
def signs_for(g,labels):
    options=[]
    for i,l in enumerate(labels):
        # deterministic selection shared across translations, independent of wording
        key=f"{g}|{'-'.join(labels)}|scope-{i}".encode()
        opts=OPTIONS[l];options.append(opts[int.from_bytes(hashlib.sha256(key).digest()[:4],"big")%len(opts)])
    return options
def fields(labels,query):
    idx=(0,1) if query=="ambiguous" else (0,) if query=="first" else (1,)
    scope_labels={str(i+1):labels[i] for i in idx}
    possible=sorted(set(scope_labels.values()),key=LABELS.index)
    return dict(scope_labels=scope_labels,possible_labels=possible,scope_ambiguous=len(idx)==2,label_underdetermined=len(possible)>1)
def answer(f,l,gold):
    clauses=[f"{f['scopes'][int(i)-1]}: {NAMES[l][v]}" for i,v in gold["scope_labels"].items()]
    s="; ".join(clauses)+". "
    if gold["scope_ambiguous"]:
        if l=="uk":s+="Предмет запиту неоднозначний. "+("Висновки різні; для однозначної відповіді слід уточнити предмет. " if gold["label_underdetermined"] else "Стан свідчень однаковий для обох можливих предметів. ")
        else:s+="The queried subject is ambiguous. "+("The conclusions differ; clarify which subject is meant for a single answer. " if gold["label_underdetermined"] else "The evidence status is the same for both possible subjects. ")
    return s+f["principle"]
def build():
    rows=[]
    for (g,l),f in load().items():
        for labels in product(LABELS,repeat=2):
            signs=signs_for(g,labels)
            w=[f["witnesses"][j].format(a=f["clauses"][0][signs[0][j]],b=f["clauses"][1][signs[1][j]]) for j in range(2)]
            case="cas26-"+hashlib.sha256((g+"|"+"|".join(labels)).encode()).hexdigest()[:16]
            for j,q in enumerate(QUERIES):
                gold=fields(labels,q)
                prompt="\n".join([f["context"],*w,f["relay"],f["questions"][j],INSTRUCTIONS[l]])
                rows.append(dict(id="cas26-row-"+hashlib.sha256((case+"|"+l+"|"+q).encode()).hexdigest()[:20],case_id=case,group_id=g,split=f["split"],domain=f["domain"],language=l,query=q,
                                 signs=[list(x) for x in signs],scope_names=list(f["scopes"]),prompt=prompt,response=answer(f,l,gold),**gold))
    return rows
def write(rows):
    for s in SPLITS:
        with (ROOT/f"{s}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==s:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())
if __name__=="__main__":
    r=build();write(r);print(Counter(x["split"] for x in r),len({x["case_id"] for x in r}))
