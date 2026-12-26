"""Evaluation-only graph compatibility probes."""
import gzip, hashlib, json
from pathlib import Path
from itertools import product, combinations
from graphs import PAIRS, decode, feasible
ROOT=Path(__file__).resolve().parent
LANGS=("uk","en")
TASKS=("certain","alternatives","clarify")
VARIANTS=("base","guess","first0","firstlast","second0","thirdlast","pair00","pairlast")
OPTIONS=("1","2","3","12","13","23","123","fixed")
def cases():
    stories={s["id"]:s for s in json.loads((ROOT/"stories.json").read_text())}
    return [{**stories[g["id"]],**g} for g in json.loads((ROOT/"graphs.json").read_text())]
def ident(*parts):return hashlib.sha256("|".join(map(str,parts)).encode()).hexdigest()[:24]
def binding(s,v):
    a,b,c=s["sizes"]
    return {"base":(),"guess":(),"first0":((0,0),),"firstlast":((0,a-1),),
            "second0":((1,0),),"thirdlast":((2,c-1),),"pair00":((0,0),(1,0)),
            "pairlast":((0,a-1),(1,b-1))}[v]
def solutions(s,g,v):
    return tuple(tuple(s["codes"][t] for t in p) for p in feasible(decode(s["graphs"][g]),s["sizes"],binding(s,v)))
def answer(ps,fixed,task):
    if task=="alternatives":return [list(p) for p in sorted(ps)]
    if task=="certain":
        result={"status":"inconsistent" if not ps else "unique" if len(ps)==1 else "multiple","fixed":fixed}
        for i in range(3):
            v={p[i] for p in ps}
            result[str(i+1)]=next(iter(v)) if len(v)==1 else None
        return result
    if task=="clarify":
        return [q for q in OPTIONS[:-1] if len(ps)>1 and len({tuple(p[int(i)-1] for i in q) for p in ps})==len(ps)]
    raise ValueError(task)
def render(s,g,v,l,task):
    ctx,*roles,f=s[l];codes=s["codes"];sizes=s["sizes"];dev=s["split"]=="dev"
    rels=decode(s["graphs"][g]);fmt=lambda i,j: f"({codes[i]}, {codes[j]})"
    if l=="uk":
        if dev:
            opening="Записи для трьох позицій мають по одному коду. Коди можуть повторюватися. Переліки пар повні: допускаються лише зазначені поєднання. Можливий варіант має задовольняти всі три переліки одночасно."
            slots=[f"Позиція {i+1} — {r}: "+", ".join(codes[:sizes[i]])+"." for i,r in enumerate(roles)]
            pairs=[f"Перелік сумісних пар {i+1},{j+1}: "+", ".join(fmt(a,b) for a,b in sorted(rel))+"." for (i,j),rel in zip(PAIRS,rels)]
            fixed=f"Окремо підтверджено: {f} = {s['fixed']}."
            if v=="base":update="Інших підтверджених відомостей немає."
            elif v=="guess":update=f"Відвідувач без доступу до журналу припускає: позиція 1 = {codes[0]}. Це не підтвердження."
            else:update="За оригіналом уточнено: "+", ".join(f"позиція {i+1} = {codes[x]}" for i,x in binding(s,v))+"."
            questions={"certain":'Поверніть лише JSON-об’єкт: "status" ("inconsistent", якщо немає варіантів; "unique", якщо один; "multiple", якщо кілька), "1", "2", "3" — код, однаковий у всіх можливих варіантах, або null, якщо невизначений чи варіантів немає; "fixed" — окремо підтверджений шифр.',
                       "alternatives":'Поверніть лише JSON-масив усіх можливих упорядкованих трійок [код 1, код 2, код 3], що задовольняють перевірені відомості. Якщо немає жодної, поверніть [].',
                       "clarify":'Які окремі запити до оригіналу гарантовано розрізнять кожен можливий варіант від усіх інших? Поверніть лише JSON-масив усіх достатніх ключів: "1", "2", "3", "12", "13", "23", "123" (коди названих позицій разом), "fixed" (незалежний шифр). Якщо варіантів нуль або один, поверніть [].'}
        else:
            opening="Звірений уривок обліку задає один можливий код на кожну позицію; повторення коду дозволено. У кожному списку нижче наведено всі дозволені пари відповідних позицій. Не допускайте трійок, що порушують хоча б один список."
            slots=[f"{i+1}. {r} — "+", ".join(reversed(codes[:sizes[i]]))+"." for i,r in enumerate(roles)]
            pairs=[f"Звірені поєднання {i+1}→{j+1}: "+", ".join(fmt(a,b) for a,b in sorted(rel,reverse=True))+"." for (i,j),rel in reversed(list(zip(PAIRS,rels)))]
            fixed=f"Незалежно від відповідностей відомо: {f} — {s['fixed']}."
            if v=="base":update="Додаткового звірення кодів ще не було."
            elif v=="guess":update=f"Читач висловив здогад щодо 1 = {codes[0]}, не бачивши запису."
            else:update="Оригінал підтверджує: "+", ".join(f"{i+1} = {codes[x]}" for i,x in reversed(binding(s,v)))+"."
            questions={"certain":'Назвіть лише однозначно встановлене. JSON-об’єкт: "status" = "inconsistent" (жодної сумісної трійки), "unique" (одна), "multiple" (кілька); поля "1", "2", "3" — спільний для всіх трійок код або null, також null за відсутності трійок; "fixed" — незалежно відомий шифр.',
                       "alternatives":'Перелічіть допустимі трійки кодів у порядку позицій 1, 2, 3. Тільки JSON-масив трійок, [] за суперечливих відомостей.',
                       "clarify":'Уявіть, що можна дістати точні коди з оригіналу. Які набори позицій гарантовано відрізнять усі допустимі трійки одна від одної? Тільки JSON-масив ключів зі списку "1", "2", "3", "12", "13", "23", "123", "fixed" (окремий шифр); [] коли трійок не більше однієї.'}
    else:
        if dev:
            opening="Each of the three positions has exactly one code. Codes may repeat. Each pair list is exhaustive: only listed combinations are allowed. A possible assignment must satisfy all three lists at once."
            slots=[f"Position {i+1} — {r}: "+", ".join(codes[:sizes[i]])+"." for i,r in enumerate(roles)]
            pairs=[f"Compatible pair list {i+1},{j+1}: "+", ".join(fmt(a,b) for a,b in sorted(rel))+"." for (i,j),rel in zip(PAIRS,rels)]
            fixed=f"Separately confirmed: {f} = {s['fixed']}."
            if v=="base":update="No further verified information is available."
            elif v=="guess":update=f"A visitor who has not seen the log guesses position 1 = {codes[0]}. This is not confirmation."
            else:update="Checked against the original: "+", ".join(f"position {i+1} = {codes[x]}" for i,x in binding(s,v))+"."
            questions={"certain":'Return only a JSON object: "status" ("inconsistent" if no assignment, "unique" if one, "multiple" if several), "1", "2", "3" — each code common to every feasible assignment, or null if undetermined or no assignment exists; "fixed" — the separately confirmed identifier.',
                       "alternatives":'Return only a JSON array of all feasible ordered triples [code 1, code 2, code 3] compatible with the verified information. Return [] if none exist.',
                       "clarify":'Which single inquiries to the original record would certainly distinguish every remaining assignment from each other? Return only a JSON array of every sufficient key: "1", "2", "3", "12", "13", "23", "123" (codes of the selected positions together), "fixed" (independent identifier). Return [] for zero or one assignment.'}
        else:
            opening="The verified record fragment gives one code per position; repeated codes are permitted. Each list below contains all allowed pairs for those positions. Exclude triples violating even one list."
            slots=[f"{i+1}. {r} — "+", ".join(reversed(codes[:sizes[i]]))+"." for i,r in enumerate(roles)]
            pairs=[f"Verified combinations {i+1}→{j+1}: "+", ".join(fmt(a,b) for a,b in sorted(rel,reverse=True))+"." for (i,j),rel in reversed(list(zip(PAIRS,rels)))]
            fixed=f"Known independently of the assignments: {f} — {s['fixed']}."
            if v=="base":update="No additional code has been checked."
            elif v=="guess":update=f"A reader suggests 1 = {codes[0]} without having seen the record."
            else:update="The original confirms: "+", ".join(f"{i+1} = {codes[x]}" for i,x in reversed(binding(s,v)))+"."
            questions={"certain":'State only what is uniquely established. JSON object: "status" = "inconsistent" (no compatible triple), "unique" (one), "multiple" (several); fields "1", "2", "3" are codes common to all triples or null if undetermined or none exist; "fixed" is the independently known identifier.',
                       "alternatives":'List the compatible triples of codes in position order 1, 2, 3. Only a JSON array of triples, [] for inconsistent information.',
                       "clarify":'Suppose the exact codes can be obtained from the original. Which sets of positions would guarantee that all compatible triples are distinguishable? Only a JSON array of keys from "1", "2", "3", "12", "13", "23", "123", "fixed" (separate identifier); [] if there is at most one triple.'}
    return "\n".join([ctx,opening,*slots,*pairs,fixed,update,questions[task]])
def rows():
    out=[]
    for s in cases():
        for g,v,l,t in product(range(2),VARIANTS,LANGS,TASKS):
            ps=solutions(s,g,v)
            a=answer(ps,s["fixed"],t)
            out.append(dict(id=ident(s["id"],g,v,l,t),group=s["id"],world=ident(s["id"],g,v),split=s["split"],language=l,domain=s["domain"],
                            graph=g,variant=v,task=t,size=s["sizes"],kind=s["kind"],prompt=render(s,g,v,l,t),gold=a,
                            response=json.dumps(a,ensure_ascii=False,separators=(",",":")),eval_only=True))
    return out
def build():
    rs=rows()
    for split in ("dev","test"):
        raw="".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs if r["split"]==split).encode()
        (ROOT/f"{split}.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
if __name__=="__main__":build()
