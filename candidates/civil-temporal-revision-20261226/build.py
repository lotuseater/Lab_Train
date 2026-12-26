"""Civil temporal evidence: correction of old observation vs new later observation."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import gzip,json,hashlib,re,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("train","dev","test")
LANGS=("uk","en")
LABELS=("supported","refuted","unknown","conflicting")
SIGNS=("p","n","u")
MODES=("correction","new_observation")
TIMES=("early","late")
RELATIONS=("opposed","same_polarity","inconclusive")
LABEL_NAMES={"uk":dict(zip(LABELS,("підтверджено","спростовано","невідомо","суперечливі свідчення"))),
             "en":dict(zip(LABELS,("supported","refuted","unknown","conflicting evidence")))}
MODE_NAMES={"uk":("виправлення попереднього свідчення","нове пізніше свідчення"),"en":("correction of the earlier report","new later observation")}
RELATION_NAMES={"uk":("несуперечливі свідчення протилежних знаків у два моменти","несуперечливі свідчення однакового знака у два моменти","порівняння непевне через брак або суперечність свідчень"),
                "en":("opposite evidence states, each with no opposing report","same-polarity evidence states, each with no opposing report","comparison inconclusive because evidence is missing or conflicting")}
INSTRUCTIONS={
"uk":"Оцініть після отримання всіх повідомлень окремо обидва моменти: підтверджено, спростовано, невідомо або суперечливі свідчення. Назвіть незалежних авторів за і проти в кожному моменті, вид пізнішого повідомлення та характер порівняння двох станів свідчень. Не рахуйте переказ як новий огляд і не припускайте незмінності між моментами.",
"en":"After receiving all messages, assess the two times separately: supported, refuted, unknown, or conflicting evidence. Name the independent authors for and against each time, the later message's type and how the two evidence states compare. Do not count a relay as a new observation or assume persistence between times."
}
def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))
def load():
    out={}
    for line in (ROOT/"stories.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        g,s,d,l,ctx,a,b,t0,t1,oldA,oldB,corr,new,lateB,relay,p,n,u,q1,q2,principle=line.split("|")
        if (g,l) in out or s not in SPLITS or d not in ("science","ethics") or l not in LANGS:raise ValueError("group")
        if a==b or t0==t1 or q1==q2 or corr==new or len({p,n,u})!=3:raise ValueError("distinct fields")
        for w in (oldA,oldB,corr,new,lateB,relay):
            if w.count("{v}")!=1:raise ValueError("template")
        out[g,l]=dict(split=s,domain=d,context=ctx,authors=(a,b),times=(t0,t1),early=(oldA,oldB),
                      updates=(corr,new),lateB=lateB,relay=relay,clauses=dict(zip(SIGNS,(p,n,u))),questions=(q1,q2),principle=principle)
    for (g,l),f in out.items():
        other=out[g,LANGS[1-LANGS.index(l)]]
        if (f["split"],f["domain"])!=(other["split"],other["domain"]):raise ValueError("translation mismatch")
    return out
def snapshot(signs):
    p=[k for k,v in signs.items() if v=="p"];n=[k for k,v in signs.items() if v=="n"]
    label="conflicting" if p and n else "supported" if p else "refuted" if n else "unknown"
    return dict(label=label,for_roots=p,against_roots=n)
def relation(e,l):
    if e not in LABELS[:2] or l not in LABELS[:2]:return "inconclusive"
    return "same_polarity" if e==l else "opposed"
def fields(a,b0,b1,mode):
    rev="n" if a=="p" else "p"
    early=snapshot({"A":rev if mode=="correction" else a,"B":b0})
    late=snapshot({"A":"u" if mode=="correction" else rev,"B":b1})
    return dict(update_type=mode,early=early,late=late,comparison=relation(early["label"],late["label"]))
def answer(f,l,gold):
    lines=[]
    names=dict(zip(("A","B"),f["authors"]))
    for t,key in zip(f["times"],TIMES):
        s=gold[key];format_roots=lambda k:", ".join(names[x] for x in s[k]) or ("немає" if l=="uk" else "none")
        if l=="uk":lines.append(f"{t}: {LABEL_NAMES[l][s['label']]}; за: {format_roots('for_roots')}; проти: {format_roots('against_roots')}.")
        else:lines.append(f"{t}: {LABEL_NAMES[l][s['label']]}; for: {format_roots('for_roots')}; against: {format_roots('against_roots')}.")
    lines.append(("Пізніше повідомлення: " if l=="uk" else "Later message: ")+MODE_NAMES[l][MODES.index(gold["update_type"])]+".")
    lines.append(("Порівняння: " if l=="uk" else "Comparison: ")+RELATION_NAMES[l][RELATIONS.index(gold["comparison"])]+". "+f["principle"])
    if l=="uk":lines.append("Це оцінка свідчень, не доведення фактичного стану або безперервності між моментами.")
    else:lines.append("This assesses the evidence, not proof of the actual state or continuity between the times.")
    return "\n".join(lines)
def build():
    rows=[]
    for (g,l),f in load().items():
        for a,b0,b1 in product(("p","n"),SIGNS,SIGNS):
            # Pair id excludes update mode; opaque to avoid label-coded IDs.
            pair="ctr26-pair-"+hashlib.sha256(f"{g}|{a}{b0}{b1}".encode()).hexdigest()[:16]
            rev="n" if a=="p" else "p"
            for mode in MODES:
                world="ctr26-world-"+hashlib.sha256(f"{pair}|{mode}".encode()).hexdigest()[:16]
                clauses=f["clauses"];gold=fields(a,b0,b1,mode)
                msg=[f["early"][0].format(v=clauses[a]),f["early"][1].format(v=clauses[b0]),
                      f["updates"][MODES.index(mode)].format(v=clauses[rev]),f["lateB"].format(v=clauses[b1]),
                      f["relay"].format(v=clauses[a])]
                for q,question in enumerate(f["questions"]):
                    i="ctr26-row-"+hashlib.sha256(f"{world}|{l}|{q}".encode()).hexdigest()[:20]
                    prompt="\n".join([f["context"],*msg,question,INSTRUCTIONS[l]])
                    rows.append(dict(id=i,pair_id=pair,case_id=world,group_id=g,split=f["split"],domain=f["domain"],language=l,
                                     question=q,signs=[a,b0,b1],authors=list(f["authors"]),times=list(f["times"]),
                                     prompt=prompt,response=answer(f,l,gold),**gold))
    return rows
def write(rows):
    for s in SPLITS:
        with (ROOT/f"{s}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==s:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())
if __name__=="__main__":
    rows=build();write(rows);print(Counter(r["split"] for r in rows),len({r["case_id"] for r in rows}))
