"""Evaluation only. Deterministic rendering of authored bilingual story groups."""
import gzip, hashlib, itertools, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LANGS = ("uk","en")
TASKS = ("certain","alternatives","clarify")
VARIANTS = ("base","guess","first_nonshared","first_shared","second_shared","second_nonshared","both")
def stories(): return json.loads((ROOT/"stories.json").read_text())
def ident(*parts): return hashlib.sha256("|".join(parts).encode()).hexdigest()[:24]
def possible(codes,variant):
    a,b,c=codes
    pairs=list(itertools.product((a,b),(b,c)))
    return sorted((x,y) for x,y in pairs if x!=y and
        (variant not in ("first_nonshared","both") or x==a) and
        (variant!="first_shared" or x==b) and
        (variant!="second_shared" or y==b) and
        (variant not in ("second_nonshared","both") or y==c))
def answer(pairs,fixed,task):
    if task=="alternatives": return [list(p) for p in pairs]
    if task=="certain":
        f,s=zip(*pairs)
        return {"first":f[0] if len(set(f))==1 else None,
                "second":s[0] if len(set(s))==1 else None,"fixed":fixed}
    if task=="clarify":
        if len(pairs)==1: return []
        return [q for q,projection in (("first",lambda p:p[0]),("second",lambda p:p[1]),("both",lambda p:p))
                if len({projection(p) for p in pairs})==len(pairs)]
    raise ValueError(task)

def render(s,lang,variant,task):
    a,b,c=s["codes"];fixed=s["fixed"];ctx,r1,r2,f=s[lang]
    # Two parallel, explicitly authenticated archive readouts. No inferred truth
    # beyond the stipulated closed set of possible assignments in this exercise.
    if lang=="uk":
        if s["split"]=="dev":
            opening=f"{ctx}\nОсь усе, що надійно встановлено за первинним реєстром. Коди двох позицій різні; для кожної можливий рівно один із наведених кодів."
            constraints=f"Перша позиція — {r1}: {a} або {b}.\nДруга позиція — {r2}: {b} або {c}.\nОкремо підтверджено: {f} = {fixed}."
            updates={"base":"Нових підтверджених відомостей немає.",
                     "guess":f"Відвідувач припускає, що перша позиція має код {b}, але реєстру він не бачив. Нових підтверджених відомостей немає.",
                     "first_nonshared":f"Архіваріус за оригіналом уточнив код першої позиції: {a}.",
                     "first_shared":f"Архіваріус за оригіналом уточнив код першої позиції: {b}.",
                     "second_shared":f"Архіваріус за оригіналом уточнив код другої позиції: {b}.",
                     "second_nonshared":f"Архіваріус за оригіналом уточнив код другої позиції: {c}.",
                     "both":f"Архіваріус за оригіналом уточнив код першої позиції: {a}; код другої: {c}."}
            tasks={"certain":'Що можна встановити напевно? Поверніть лише JSON-об’єкт з полями "first", "second", "fixed": для кожної позиції код або null, якщо він не визначений однозначно; fixed — окремо підтверджений шифр.',
                   "alternatives":'Які спільні варіанти двох позицій можливі? Поверніть лише JSON-масив усіх різних пар [код першої, код другої], що не суперечать підтвердженим відомостям.',
                   "clarify":'Яке одне звернення до оригіналу запису гарантовано розрізнить усі варіанти, якщо їх кілька? Поверніть лише JSON-масив усіх достатніх варіантів запиту: "first" (код першої), "second" (код другої), "both" (обидва коди разом), "other" (окремий шифр). Якщо варіант єдиний, поверніть [].'}
        else:
            opening=f"{ctx}\nДві позиції не можуть мати однакового коду. Доступний перевірений фрагмент обліку; інших можливих кодів для цих позицій немає."
            constraints=f"1. {r1} — один із кодів {b}, {a}.\n2. {r2} — один із кодів {c}, {b}.\nНезалежно від відповідностей точно відомо: {f} — {fixed}."
            updates={"base":"Інші відомості ще не звіряли.",
                     "guess":f"Хтось із читачів припускає для позиції 1 код {b}; це здогад без доступу до записів.",
                     "first_nonshared":f"Звірення з оригіналом встановило для позиції 1 код {a}.",
                     "first_shared":f"Звірення з оригіналом встановило для позиції 1 код {b}.",
                     "second_shared":f"Звірення з оригіналом встановило для позиції 2 код {b}.",
                     "second_nonshared":f"Звірення з оригіналом встановило для позиції 2 код {c}.",
                     "both":f"Звірення з оригіналом встановило для позиції 2 код {c}, а для позиції 1 — {a}."}
            tasks={"certain":'Назвіть тільки однозначно встановлене, не перелічуючи варіанти. Формат JSON: "first" і "second" — відповідні коди (null для невизначеного), "fixed" — незалежно підтверджений код.',
                   "alternatives":'Перелічіть усі допустимі поєднання, не змішуючи несумісні записи. Відповідь — JSON-масив пар [код 1, код 2].',
                   "clarify":'Уявіть, що можна дістати справжній запис. Які з таких окремих запитів гарантовано відрізнять кожне допустиме поєднання від усіх інших: код 1 ("first"), код 2 ("second"), пара кодів ("both"), незалежний шифр ("other")? Тільки JSON-масив відповідних ключів; [] якщо нічого уточнювати не потрібно.'}
    else:
        if s["split"]=="dev":
            opening=f"{ctx}\nHere is everything reliably established from the primary register. The two positions have distinct codes; each has exactly one of the listed codes."
            constraints=f"First position — {r1}: {a} or {b}.\nSecond position — {r2}: {b} or {c}.\nSeparately confirmed: {f} = {fixed}."
            updates={"base":"No further verified information is available.",
                     "guess":f"A visitor guesses the first position has code {b}, but has not seen the register. No further verified information is available.",
                     "first_nonshared":f"The archivist checked the original and identified the first position's code: {a}.",
                     "first_shared":f"The archivist checked the original and identified the first position's code: {b}.",
                     "second_shared":f"The archivist checked the original and identified the second position's code: {b}.",
                     "second_nonshared":f"The archivist checked the original and identified the second position's code: {c}.",
                     "both":f"The archivist checked the original and identified the first position's code: {a}; the second's: {c}."}
            tasks={"certain":'What can be established with certainty? Return only a JSON object with "first", "second", "fixed": each position\'s code or null if not uniquely determined; fixed is the separately confirmed identifier.',
                   "alternatives":'Which joint assignments of the two positions remain possible? Return only a JSON array of all distinct pairs [first code, second code] compatible with the verified information.',
                   "clarify":'Which single inquiry to the original register is guaranteed to distinguish all possibilities, if more than one remains? Return only a JSON array of every sufficient query: "first" (first code), "second" (second code), "both" (both codes together), "other" (separate identifier). Return [] if only one possibility remains.'}
        else:
            opening=f"{ctx}\nThe two positions cannot share a code. A verified fragment of the record is available; no other codes are possible for these positions."
            constraints=f"1. {r1} — one of {b}, {a}.\n2. {r2} — one of {c}, {b}.\nKnown independently of the assignments: {f} — {fixed}."
            updates={"base":"Nothing else has been checked against the original yet.",
                     "guess":f"A reader suggests code {b} for position 1; it is a guess without access to the records.",
                     "first_nonshared":f"Checking the original established code {a} for position 1.",
                     "first_shared":f"Checking the original established code {b} for position 1.",
                     "second_shared":f"Checking the original established code {b} for position 2.",
                     "second_nonshared":f"Checking the original established code {c} for position 2.",
                     "both":f"Checking the original established code {c} for position 2 and {a} for position 1."}
            tasks={"certain":'State only what is uniquely established, without listing alternatives. JSON format: "first" and "second" are the respective codes (null if undetermined), "fixed" is the independently confirmed code.',
                   "alternatives":'List every compatible combination, without mixing incompatible records. Respond with a JSON array of pairs [code 1, code 2].',
                   "clarify":'Imagine the authentic record can be obtained. Which of these individual inquiries would certainly distinguish every compatible combination from all the others: code 1 ("first"), code 2 ("second"), the pair of codes ("both"), or the independent identifier ("other")? Only a JSON array of the applicable keys; [] if no clarification is needed.'}
    return "\n".join((opening,constraints,updates[variant],tasks[task]))

def rows():
    result=[]
    for s in stories():
        for variant in VARIANTS:
            ps=possible(s["codes"],variant)
            for lang,task in itertools.product(LANGS,TASKS):
                gold=answer(ps,s["fixed"],task)
                result.append(dict(id=ident(s["id"],variant,lang,task),group=s["id"],world=ident(s["id"],variant),
                                   split=s["split"],language=lang,domain=s["domain"],variant=variant,task=task,
                                   prompt=render(s,lang,variant,task),gold=gold,response=json.dumps(gold,ensure_ascii=False,separators=(",",":"))))
    return result

def build():
    data=rows()
    for split in ("dev","test"):
        raw="".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in data if r["split"]==split).encode()
        (ROOT/f"{split}.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
if __name__=="__main__": build()
