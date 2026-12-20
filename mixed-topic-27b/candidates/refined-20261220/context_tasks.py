"""Evidence bounds, arguments for a single draft and class-specific metrics."""
from fractions import Fraction
import json
from random import Random
import re


def repair(r):
    if (r.get("source") != "skills.py" or r.get("language") != "en" or r.get("split") != "train"
            or r.get("topic") not in ("planning", "english-evidence")):
        return None
    p, a, source = r["prompt"], r["response"], r["source_id"]
    if r["topic"] == "planning" and source.startswith("skills-v2/planning/03/"):
        m = re.fullmatch(r"At (\d\d:\d\d) room (\w+) is free for (\d+) minutes, then reserved for "
                         r"(\d+) minutes, then free all afternoon. Schedule the earliest uninterrupted "
                         r"(\d+)-minute interview\.", p)
        if m:
            start, room, short, pause, duration = m.groups()
            text = (f"Start no earlier than {start}. Room {room} is free for {short} minutes from {start}, "
                    f"then reserved for {pause} minutes. It is free again immediately after that booking "
                    f"until 18:00. Schedule the earliest uninterrupted {duration}-minute interview.")
            return text, a, "room-release"
    if r["topic"] == "english-evidence" and source.startswith("skills-v2/english-evidence/04/"):
        m = re.fullmatch(r"Of (\d+) visitors at \w+, (\d+) volunteered for a survey\. All volunteers "
                         r"liked the exhibit\. Can I report that every visitor liked it\?", p)
        if m:
            n, yes = map(int, m.groups())
            old = (f"No. Only the {yes} volunteers reported their views. "
                   f"The other {n-yes} visitors’ opinions are unknown.")
            if a == old:
                # The premise does not specify who reported an opinion.
                text = (f"No. The statement covers the {yes} volunteers. It gives no information about "
                        f"whether the other {n-yes} visitors liked the exhibit.")
                return p, text, "survey-attribution"


def _item(topic, family, key, variant, lang, prompt, response):
    return dict(topic=topic, family=family, group=f"{family}-{key:02}", variant=variant,
                lang=lang, prompt=prompt, response=response)


def _surveys(i):
    # Fixed threshold, sample size and population, different respondent opinions.
    n, absent = 75 + 2*i, 5 + i % 8
    threshold = 34 + (7*i) % 21
    for label, yes in (("certain", threshold), ("open", threshold-absent),
                       ("impossible", threshold-absent-1)):
        low, high = yes, yes+absent
        for lang in ("en", "uk"):
            if lang == "en":
                prompt = (f"A gallery had {n} visitors. Exactly {n-absent} of them answered a survey. Of these, {yes} liked the exhibit "
                          "and the rest disliked it. Each other visitor could hold either view. "
                          f"A draft says at least {threshold} visitors liked the exhibit. Is that claim "
                          "supported, contradicted or unresolved? Give the tight bounds and justify them.")
                verdict = {"certain":"Supported", "open":"Unresolved", "impossible":"Contradicted"}[label]
                answer = (f"{verdict}. {n} − {n-absent} = {absent} views are unknown. If none of those "
                          f"visitors liked the exhibit the count is {low}. If all did, it is {high}. "
                          f"The possible counts range from {low} to {high} inclusive.")
                topic = "english-evidence"
            else:
                prompt = (f"Усього відвідувачів галереї — {n}. Кількість опитаних серед них — {n-absent}. "
                          "Їх запитали, чи сподобалася їм виставка. "
                          f"Кількість відповідей «так» — {yes}, решта — «ні». "
                          "Кожен, хто не відповів, міг мати будь-яку з цих думок. "
                          "У звіті стверджують, що кількість відвідувачів, яким сподобалася виставка, "
                          f"становить щонайменше {threshold}. "
                          "Чи підтверджують це дані, спростовують чи залишають питання відкритим? "
                          "Укажи й обґрунтуй найвужчі можливі межі.")
                verdict = {"certain":"Підтверджують", "open":"Даних недостатньо", "impossible":"Спростовують"}[label]
                answer = (f"{verdict}. Кількість відвідувачів, які не відповіли, — {n} − {n-absent} = {absent}. "
                          f"Якщо виставка не сподобалася жодному з них, маємо {low}. Якщо всім, то {high}. "
                          f"Можливі значення — від {low} до {high} включно.")
                topic = "analysis"
            yield _item(topic, "survey-bounds", i, label, lang, prompt, answer)


def _drafts(i):
    # Two independent requests share the same schema. Exactly one is relevant.
    rng = Random(127200 + i)
    fields = ["room", "start", "duration_minutes"]
    wanted = ("A", "B")[i % 2]
    other = "A" if wanted == "B" else "B"
    values = {name: {"room":f"R{200+3*i+j}", "start":f"{8+i%5+j:02}:{5*(i%12):02}",
                     "duration_minutes":15+5*(i%6+j)} for j,name in enumerate(("A", "B"))}
    order = rng.sample(["A","B"], 2)
    field_order = {name:rng.sample(fields, 3) for name in order}
    for k in range(4):
        missing = fields[k] if k < 3 else None
        drafts = {}
        for name in order:
            omit = missing if name == wanted else fields[(k+1)%3]
            drafts[name] = {key:values[name][key] for key in field_order[name] if key != omit}
        payload = json.dumps(drafts, separators=(",", ":"))
        for lang in ("en", "uk"):
            if lang == "en":
                prompt = ("The mock function reserve(room, start, duration_minutes) requires all three arguments. "
                          f"Use only draft {wanted}. Draft {other} is a separate booking. Ask one question "
                          "for the missing argument, or return only the JSON arguments if complete.")
                questions = {"room":"Which room should I reserve?", "start":"What time should the booking start?",
                             "duration_minutes":"How many minutes should the booking last?"}
            else:
                prompt = ("Умовна функція reserve(room, start, duration_minutes) потребує всіх трьох аргументів. "
                          f"Використай лише чернетку {wanted}. Чернетка {other} стосується іншого бронювання. "
                          "Постав одне запитання про відсутнє значення. Якщо даних достатньо, поверни лише "
                          "аргументи у форматі JSON.")
                questions = {"room":"Який зал забронювати?", "start":"На котру годину забронювати зал?",
                             "duration_minutes":"На скільки хвилин забронювати зал?"}
            response = questions[missing] if missing else json.dumps(values[wanted], separators=(",", ":"))
            yield _item("tool-use", "draft-scope", i, f"case-{k}", lang, prompt+"\n"+payload, response)


def _score(a, b, uk):
    if b == 0:
        return "не визначено" if uk else "undefined"
    raw = f"{a}/{b}"
    v = str(Fraction(a,b))
    return raw if v == raw else f"{raw} = {v}"


def _metrics(i):
    # Score either class on precisely the same observations. The right-hand
    # diagonal varies by one independently of the metric and positive label.
    a, b, c = 20+i, i % 6 + 1, 8 + i%7
    if i >= 18:
        a = 3 if i == 23 else 0
        if i in (18, 19, 22, 23):
            b = 0
        if i in (20, 21, 22, 23):
            c = 0
    for d in (72+2*i, 73+2*i):
        data = f"    A   B\nA   {a}   {b}\nB   {c}   {d}"
        for positive in "AB":
            tp, fp, fn = (a,c,b) if positive == "A" else (d,b,c)
            for lang in ("en", "uk"):
                uk = lang == "uk"
                prompt = (f"Рядки показують справжні класи, стовпці — прогнози. Позитивний клас — {positive}. "
                          "Обчисли precision, recall та F1 без округлення. Для F1 скористайся "
                          "2TP/(2TP + FP + FN). Показник із нульовим знаменником познач як невизначений."
                          if uk else
                          f"Rows give actual classes, columns give predictions. The positive class is {positive}. "
                          "Find precision, recall and F1 exactly. Compute F1 as 2TP/(2TP + FP + FN). "
                          "Mark each score with a zero denominator as undefined.")
                answer = (f"TP = {tp}, FP = {fp}, FN = {fn}. Precision = {_score(tp,tp+fp,uk)}. "
                          f"Recall = {_score(tp,tp+fn,uk)}. F1 = {_score(2*tp,2*tp+fp+fn,uk)}.")
                yield _item("machine-learning", "class-metrics", i, f"p{positive.lower()}-{d%2}",
                            lang, prompt+"\n"+data, answer)


def rows():
    for i in range(24):
        yield from _surveys(i)
        yield from _drafts(i)
        yield from _metrics(i)
