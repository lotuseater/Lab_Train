"""Align FLDx2 answer instructions, plus original finite-model exercises."""
from functools import lru_cache
from random import Random
import re

SOURCE = "gen:hitachi-nlp/FLDx2@4ed4bc0dac57ebe4b34020070f29f8105d672e57"
OLD = ('Based on the provided facts ($facts$), verify the hypothesis ($hypothesis$). '
       'Conclude with one of the markers: "__PROVED__" for proven, "__DISPROVED__" '
       'for disproven, or "__UNKNOWN__" if uncertain.')
FORM = ("Use only the given facts to evaluate the hypothesis. Use __PROVED__ if the hypothesis "
        "follows, __DISPROVED__ if its negation follows, or __UNKNOWN__ if neither follows.")
WORK = ("For a determinate result, give a derivation using the numbered facts, then the marker. "
        "In the last proof step, 'hypothesis' denotes the conclusion established, which is the "
        "negation in a disproof. If neither conclusion follows, write only __UNKNOWN__.")
SHORT = "Write only the marker."
# Keep the source's variation in the requests to analyze, examine and reason in stages.
REQUESTS = {
    "Let's analyze this step by step.": "Analyze the evidence in steps.",
    "Let's break it down step by step.": "Break the inference into steps.",
    "Let's consider this in stages.": "Consider the evidence in stages.",
    "Let's examine this step by step.": "Examine the facts in order of relevance.",
    "Let's tackle this step by step.": "Check the relevant facts one by one.",
    "Let's think about this logically": "Check the logical consequences of the facts.",
    "Let's think step by step.": "Trace the steps of the inference.",
    "Let's work through this step by step.": "Work through the evidence in stages.",
}
VERB = re.compile(r"\bdoes not (occur|happen|take(?=s place\b))s\b")


def repair(r):
    if (r.get("topic") != "logic" or r.get("language") != "en" or r.get("split") != "train"
            or r.get("author") != SOURCE or not r.get("source_id", "").startswith("fld-")
            or not r["prompt"].startswith(OLD)):
        return None
    intro, body = r["prompt"].split("$facts$ = ")
    facts, hypothesis = body.split(" ; $hypothesis$ = ")
    claim, extra = hypothesis.split(" ; $proof$ = ")
    if extra not in ("", " You can take shortcuts in your thought."):
        raise ValueError("unexpected FLD suffix")
    # Choose the response format from the original request alone.
    worked = intro.startswith(OLD+"\n\nLet's ")
    if not worked and intro != OLD+" ":
        raise ValueError("unexpected FLD request")
    task = REQUESTS[intro[len(OLD):].strip()]+" "+WORK if worked else SHORT
    prompt = f"{FORM} {task}\nFacts\n{facts}\nHypothesis\n{claim}"
    return (VERB.sub(r"does not \1", prompt), VERB.sub(r"does not \1", r["response"]),
            "fld-proof-format" if worked else "fld-marker-format")


NAMES = "ABCDE"
# Bit i in each mask corresponds to assignment i written in binary, A first.
ALL = (1 << 32) - 1
MASK = {(j,b): sum(1 << i for i in range(32) if i >> (4-j) & 1 == b)
        for j in range(5) for b in range(2)}


def signature(clauses):
    """Invariant under rule order, variable renaming and consistent Boolean reversals."""
    return tuple(sorted(tuple(sorted((len(a & b), len(dict(a).keys() & dict(b).keys()))
                                     for b in clauses)) for a in clauses))


def models(clauses):
    allowed = ALL
    for c in clauses:
        rule = 0
        for literal in c:
            rule |= MASK[literal]
        allowed &= rule
    return allowed


@lru_cache(maxsize=1)
def panels():
    rng = Random(2026122020)
    found, used = [], set()
    for _ in range(50000):
        clauses = []
        for width in (2,2,2,2,3,3,3,3):
            clause = frozenset((j, rng.randrange(2)) for j in rng.sample(range(5), width))
            if any(c <= clause for c in clauses):
                break
            clauses.append(clause)
        if len(clauses) != 8:
            continue
        full = models(clauses)
        if not 3 <= full.bit_count() <= 5:
            continue
        fixed = [[i for i in range(5) if full & MASK[i,v] == full] for v in (0,1)]
        if any(len(items) != 1 for items in fixed):
            continue
        key = signature(clauses)
        if key in used:
            continue
        used.add(key)
        rng.shuffle(clauses)
        targets = [items[0] for items in fixed]
        targets.append(rng.choice([i for i in range(5) if i not in targets]))
        found.append((tuple(clauses), tuple(sorted(targets))))
        if len(found) == 90:
            return tuple(found)
    raise ValueError("too few distinct Boolean rule sets")


TEXT = {
    "en": ("A, B, C, D and E are bits. Every numbered rule must hold. Within a rule, at least one "
           "equality must hold.", "Claim", "List all valid five-bit strings in ABCDE order. "
           "Which rules, if removed one at a time, change the verdict? For each, give one newly "
           "valid string that shows the change. End with __PROVED__ if the original claim holds "
           "in all valid strings, __DISPROVED__ if in none, or __UNKNOWN__ if in some but not all.",
           "Valid strings", "Fraction satisfying the claim", "Rules whose removal changes the verdict, with witnesses",
           "Removing a rule preserves both kinds of witness, so the verdict cannot change."),
    "uk": ("A, B, C, D та E — біти. Кожне пронумероване правило має виконуватися. У кожному "
           "правилі має виконуватися хоча б одна рівність.", "Твердження",
           "Перелічи всі допустимі п’ятибітові рядки в порядку ABCDE. Вилучення яких правил "
           "по одному змінює висновок? Для кожного такого правила наведи один новий допустимий "
           "рядок, що показує цю зміну. Наприкінці вкажи __PROVED__, якщо початкове твердження "
           "істинне для всіх допустимих рядків, __DISPROVED__, якщо для жодного, або __UNKNOWN__, "
           "якщо лише для частини.", "Допустимі рядки", "Частка рядків, для яких твердження істинне",
           "Правила, вилучення яких змінює висновок, і нові приклади",
           "Після вилучення правила залишаються приклади обох типів, тому висновок не зміниться."),
}


def rows():
    for n, (clauses, targets) in enumerate(panels()):
        rules = "\n".join(f"{i}. " + " ∨ ".join(f"{NAMES[k]}={b}" for k,b in sorted(c))
                          for i,c in enumerate(clauses, 1))
        full = models(clauses)
        removed = [models(clauses[:i]+clauses[i+1:]) for i in range(8)]
        valid = ", ".join(f"{i:05b}" for i in range(32) if full >> i & 1)
        for j in targets:
            for v in (0,1):
                target = MASK[j,v]
                count = (full & target).bit_count()
                label = ("__PROVED__" if count == full.bit_count() else
                         "__DISPROVED__" if not count else "__UNKNOWN__")
                witnesses = []
                if label != "__UNKNOWN__":
                    opposite = target if not count else ALL ^ target
                    for i, mask in enumerate(removed, 1):
                        new = mask & opposite
                        if new:
                            witness = (new & -new).bit_length()-1
                            witnesses.append(f"{i} → {witness:05b}")
                    if not witnesses:
                        raise ValueError("expected a single-rule witness")
                for lang, (intro, claim, task, title, match, why, stable) in TEXT.items():
                    prompt = f"{intro}\n{rules}\n{claim}: {NAMES[j]}={v}. {task}"
                    reason = f"{why}: {', '.join(witnesses)}." if witnesses else stable
                    ans = f"{title}: {valid}. {match}: {count}/{full.bit_count()}. {reason} {label}"
                    yield dict(topic="logic", family="rule-witnesses", group=f"board-{n:03d}",
                               variant=f"bit-{NAMES[j]}-{v}", lang=lang, prompt=prompt, response=ans)
