"""Recover the clauses of the November tag and Boolean tasks, retaining their answers."""
import re

TAGS = re.compile(
    r"old cans|sharp blades|dry ropes|wooden blocks|small bolts|marked boxes|glass bottles|"
    r"labelled crates|wet sacks|new jars|steel tools|brass keys|long pipes|heavy parcels|metal lids|clean trays"
)
BE = ("tank is full", "valve is open", "door is shut", "switch is up", "lamp is lit",
      "tray is empty", "pipe is cold", "lid is tight", "gauge is high", "filter is clean",
      "wire is warm", "seal is worn")
DO = ("fan turns", "pump runs", "belt moves", "alarm rings", "sensor blinks", "motor hums")
UK = ("кран відкритий", "бак повний", "двері зачинені", "сигналізація дзвонить",
      "лампа світиться", "стрілка висока", "стрічка рухається", "кришка щільна",
      "перемикач угорі", "труба холодна", "фільтр чистий", "мотор гудить",
      "вентилятор крутиться", "дріт теплий", "насос працює", "лоток порожній",
      "ущільнювач зношений", "датчик блимає")
# The two alternatives for each atom are the affirmative and the negative.
WORDS = {"the "+s: ("the "+s, "the "+s.replace(" is ", " is not ")) for s in BE}
for pair in DO:
    name, verb = pair.split()
    WORDS["the "+pair] = ("the "+pair, f"the {name} does not {verb[:-1]}")
for pair in UK:
    WORDS[pair] = (pair, pair.replace(" ", " не ", 1))
WORDS["стрілка висока"] = ("стрілка приладу піднята", "стрілка приладу не піднята")
WORDS["кришка щільна"] = ("кришка щільно прилягає", "кришка не прилягає щільно")
ATOM = re.compile("|".join(WORDS))
CLAUSE = re.compile(r"(?:it is false that |хибно, що )?(" + ATOM.pattern + ")")

IMPLIES = {"X only if X", "X implies X", "if X, then X", "whenever X, it follows that X",
           "should X be the case, X is the case as well", "з X випливає X",
           "якщо X, то X", "коли X, тоді X"}
EITHER = {"at least one of these statements holds: X; X", "at least one statement here is true: X; X",
          "the statements X and X cannot both be false", "at least one of X and X is true",
          "X or X, and at least one of them holds", "принаймні одне твердження істинне: «X» або «X»",
          "не може бути так, що обидва твердження хибні: «X» і «X»", "принаймні одне з двох: X або X"}
NEGATIVE = {"X is false", "X does not hold", "it is not the case that X",
            "не є так, що X", "X не виконується"}


def boolean(s, uk, query):
    terms = list(CLAUSE.finditer(s))
    form = CLAUSE.sub("X", s)
    if len(terms) == 1:
        term, = terms
        if not query and form not in NEGATIVE | {"X", "fact: X", "we know that X", "it is given that X",
                                                  "відомо, що X", "факт: X"}:
            raise ValueError(s)
        return WORDS[term[1]][(term[0] != term[1]) ^ (form in NEGATIVE)].capitalize()
    if query:
        raise ValueError(s)
    x, y = (WORDS[t[1]][t[0] != t[1]] for t in terms)
    if form in IMPLIES:
        return f"Якщо {x}, то {y}" if uk else f"If {x}, then {y}"
    if form in EITHER:
        return (f"Істинне щонайменше одне з двох тверджень «{x}» і «{y}»" if uk
                else f"Either {x} or {y}, or both")
    raise ValueError(s)


def tagged(s):
    x, y = TAGS.findall(s)
    form = TAGS.sub("X", s).split(": ")[-1].split("?")[0]
    if form in {"all X are X", "each X is also X", "every object in the category X also belongs to X",
                "an object in the category X is always in X"}:
        return f"Every object tagged “{x}” is also tagged “{y}”"
    if form in {"nothing among X is X", "no X are X", "none of X is among X",
                "no object belongs to both X and X", "no X are ever X"}:
        return f"No object has both tags “{x}” and “{y}”"
    if form in {"there are X that are X", "some X are X", "some of X are X",
                "at least one object belongs to both X and X"}:
        return f"At least one object has both tags “{x}” and “{y}”"
    raise ValueError(s)


def task(tags, uk, probability):
    if not probability:
        if uk:
            return ("Дай відповідь одним словом. Напиши «доведено», якщо твердження випливає з умов, "
                    "«спростовано», якщо з умов випливає його заперечення, або «невідомо» в решті випадків.")
        return ("Answer in one word. Use proved if the premises imply the claim, disproved if they "
                "imply its negation, and unknown otherwise.")
    if uk:
        return ("Вважай усі набори значень істинності простих тверджень, що задовольняють умови, "
                "рівноймовірними. Запиши ймовірність наведеного твердження нескоротним дробом "
                "(для нуля й одиниці пиши 0/1 і 1/1 відповідно).")
    choices = ("assignments of the named tags to the distinct objects" if tags else
               "assignments of truth values to the basic statements")
    return (f"Choose uniformly among all {choices} that satisfy the premises. "
            "Give the probability of the claim as a reduced fraction, using 0/1 for zero and 1/1 for one.")


def repair(r):
    if (r.get("topic") not in ("logic", "probability") or r.get("split") != "train"
            or r.get("source") != "reason-mix-ids/2b-writer-1203/train.jsonl"
            or not r.get("source_id", "").startswith("reason-20261130-")):
        return None
    p = r["prompt"]
    if "\n" in p or any(x in p for x in ("fresh independent draw for that lamp. ",
                                          "якого стосується це правило. ", "Rule ", "Правило ")):
        return None
    tags = "Category names are tags that may overlap." in p
    uk = r["language"] == "uk"
    parts = p.lower().split(". ")
    title = p.split(". ")[0] + "."
    title = {"Кілька тверджень про майстерню відомі.": "Про майстерню відомо таке.",
             "A few statements about a workshop are known.": "These notes describe a workshop.",
             "The notebook holds these statements.": "These statements come from a notebook.",
             "Read what is written about a machine.": "Read the notes about a machine."}.get(title, title)
    if tags:
        n, = re.findall(r"exactly (\d+) distinct objects", parts[1])
        intro = (f"There are exactly {n} distinct objects. Category names are arbitrary tags. "
                 "Each object may have any subset of the tags, including none. A tag may go unused.")
        items = [tagged(s) for s in parts[4:] if TAGS.search(s)]
    elif ATOM.search(parts[1]):
        intro = "Використовуй лише наведені умови." if uk else "Use only the following premises."
        lines = [s for s in parts[1:] if ATOM.search(s)]
        items = [boolean(s, uk, i == len(lines)-1) for i, s in enumerate(lines)]
    else:
        return None
    if len(items) < 2:
        raise ValueError(p)
    label = "Перевір таке твердження." if uk else "Evaluate the following claim."
    text = [title + " " + intro, *("- " + item + "." for item in items[:-1]),
            label, items[-1] + ".", task(tags, uk, r["topic"] == "probability")]
    reason = "tag-quantifiers" if tags else "boolean-clauses"
    return "\n".join(text), r["response"], reason
