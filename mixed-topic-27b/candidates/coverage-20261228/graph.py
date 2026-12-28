"""Generate compact signed implication DAGs and evaluate rendered clauses."""

from itertools import product
import random
import re


LANGS = ("en", "uk")
FAMILIES = {
    "train": ("clay-tests", "dye-samples", "wood-joins"),
    "held": ("paper-fibres", "lens-checks"),
}
SETTINGS = {
    "clay-tests": ("Clay test notes", "Нотатки про випробування глини"),
    "dye-samples": ("Dye sample record", "Журнал проб барвника"),
    "wood-joins": ("Joinery test card", "Картка випробувань з’єднань"),
    "paper-fibres": ("Paper fibre notebook", "Зошит спостережень за волокнами паперу"),
    "lens-checks": ("Lens inspection notes", "Нотатки огляду лінз"),
}
ATOM = r"[A-Z]{2}[2-9]"
CELL = tuple(product(range(2), repeat=4))


def shape(rng, split):
    # A lane has a shared prefix, disjoint arms, their join and an optional tail.
    # Each arm end is essential: no other arm derives it.
    lanes = []
    for _ in range(2):
        arity = 2 if split == "train" else 3
        while True:
            prefix, tail = rng.randrange(3), rng.randrange(3)
            arms = sorted(rng.randint(1, 3) for _ in range(arity))
            if prefix + sum(arms) + tail <= 6:
                break
        steps = [(i,) for i in range(prefix)]
        ends = []
        for length in arms:
            ancestor = prefix
            for _ in range(length):
                steps.append((ancestor,))
                ancestor = len(steps)
            ends.append(ancestor)
        steps.append(tuple(ends))
        for _ in range(tail):
            steps.append((len(steps),))
        lanes.append(tuple(steps))
    return tuple(lanes)


def closure(facts, rules):
    depth = {fact: 0 for fact in facts}
    used = {}
    for level in range(1, len(rules) + 1):
        update = {}
        for i, (premises, conclusion) in enumerate(rules, 1):
            if conclusion not in depth and all(x in depth for x in premises):
                update.setdefault(conclusion, i)
        if not update:
            break
        used.update(update)
        depth.update({conclusion: level for conclusion in update})
    return depth, used


def satisfiable(clauses, assignment=None):
    """Independent CNF check. Literals are signed integers."""
    assignment = {} if assignment is None else assignment.copy()
    while True:
        pending = []
        for clause in clauses:
            if any(assignment.get(abs(x)) == (x > 0) for x in clause):
                continue
            choices = tuple(x for x in clause if abs(x) not in assignment)
            if not choices:
                return False
            pending.append(choices)
        if not pending:
            return True
        shortest = min(pending, key=len)
        pivot = shortest[0]
        if len(shortest) > 1:
            return any(satisfiable(pending, {**assignment, abs(pivot): value}) for value in (False, True))
        assignment[abs(pivot)] = pivot > 0
        clauses = pending


def oracle(facts, rules, query):
    base = sorted({x.lstrip("-") for x in (*facts, query, *(
        item for premises, result in rules for item in (*premises, result)))})
    lookup = {name: i for i, name in enumerate(base, 1)}
    def lit(x):
        return -lookup[x[1:]] if x.startswith("-") else lookup[x]
    clauses = [(lit(fact),) for fact in facts]
    clauses.extend(tuple(-lit(x) for x in premises) + (lit(result),) for premises, result in rules)
    pos = satisfiable([*clauses, (lit(query),)])
    neg = satisfiable([*clauses, (-lit(query),)])
    if not pos and not neg:
        raise ValueError("inconsistent premises")
    return "unknown" if pos and neg else "true" if pos else "false"


def proof_order(target, used, rules):
    proof = {}
    def visit(node):
        if node in used and used[node] not in proof:
            i = used[node]
            for premise in rules[i - 1][0]:
                visit(premise)
            proof[i] = None
    visit(target)
    return tuple(proof)


def world_rows(split, family, index, dag, rng):
    alphabet = "BCDEFGHJKLMNPQRST"
    codes = rng.sample([f"{a}{b}{n}" for a in alphabet for b in "ACDEFGHJKLMN" for n in range(2, 10)], 24)
    lanes = (codes[:1+len(dag[0])], codes[8:9+len(dag[1])])
    guards, query = codes[16:18], codes[18]
    rules = [(tuple(lane[i] for i in premises), lane[step])
             for lane, steps in zip(lanes, dag, strict=True) for step, premises in enumerate(steps, 1)]
    order = rng.sample(range(len(rules) + 2), len(rules) + 2)
    identifier = f"coverage-graph-{split}-{family}-{index:03d}"
    for branch, guard, swap, sign in CELL:
        facts = (lanes[branch][0], guards[guard])
        exits = [
            ((lane[-1], guards[j ^ swap]), query if (j ^ sign) == 0 else "-" + query)
            for j, lane in enumerate(lanes)
        ]
        arranged = tuple((rules + exits)[i] for i in order)
        depths, used = closure(facts, arranged)
        verdict = oracle(facts, arranged, query)
        target = query if verdict == "true" else "-" + query
        measured = ("true" if query in depths else "false" if "-" + query in depths else "unknown")
        expected = ("true" if (branch ^ sign) == 0 else "false") if guard == branch ^ swap else "unknown"
        if verdict != measured or verdict != expected:
            raise ValueError("a structural intervention no longer holds")
        depth = depths.get(target)
        for language in LANGS:
            row_id = f"{identifier}-{language}-{branch}{guard}{swap}{sign}"
            prompt = render(language, split, family, facts, arranged, query)
            response = worked(language, verdict, target, arranged, proof_order(target, used, arranged))
            key = {"id": row_id, "group_id": identifier, "language": language, "family": family,
                   "verdict": verdict, "depth": depth, "cell": [branch, guard, swap, sign]}
            yield {"id": row_id, "prompt": prompt}, response, key


def format_lit(value, language):
    if value.startswith("-"):
        return ("not " if language == "en" else "не ") + value[1:]
    return value


def render(language, split, family, facts, rules, query):
    setting = SETTINGS[family][LANGS.index(language)]
    en = language == "en"
    opening = (("Recorded: " if en else "Записано: ") + ", ".join(facts) + ".")
    rows = []
    for i, (premises, target) in enumerate(rules, 1):
        text = (" + " if split == "held" else (" and " if en else " і ")).join(premises)
        end = format_lit(target, language)
        if split == "train":
            clause = f"If {text}, record {end}." if en else f"Якщо {text}, запишіть {end}."
        else:
            clause = f"Record {end} when {text}." if en else f"Запишіть {end} за наявності {text}."
        rows.append(f"{i}) {clause}")
    if en:
        task = (f"Does {query} follow? Write true, false or unknown first. "
                "Explain from the notes. Every condition in a rule is required. "
                "Use false only if the opposite follows.")
    else:
        task = (f"Чи випливає {query}? Спершу напишіть «істина», «хиба» або «невідомо». "
                "Поясніть за записами. Усі умови правила обов’язкові. Хиба лише коли випливає заперечення.")
    return "\n".join((setting, opening, *rows, task))


def worked(language, verdict, target, rules, proof):
    en = language == "en"
    labels = {"true": "істина", "false": "хиба", "unknown": "невідомо"}
    label = verdict if en else labels[verdict]
    if verdict == "unknown":
        why = ("Neither exit has all its conditions established."
               if en else "Для жодного висновку не встановлено всіх умов.")
        return f"{label}\n{why}"
    lines = []
    for i in proof:
        premises, result = rules[i-1]
        joined = (" and " if en else " і ").join(premises)
        line = f"Rule {i}: {joined} gives {format_lit(result, language)}." if en else (
            f"Правило {i}: з {joined} випливає {format_lit(result, language)}.")
        lines.append(line)
    if not lines or rules[proof[-1]-1][1] != target:
        raise ValueError("incomplete worked proof")
    return "\n".join((label, *lines))


def parse(text):
    """Reparse only visible text, with no generator facts, rules or labels."""
    _, recorded, *middle, task = text.splitlines()
    en = recorded.startswith("Recorded: ")
    lang = "en" if en else "uk"
    facts = tuple(re.findall(ATOM, recorded))
    query, = re.findall(ATOM, task)
    patterns = (
        r"(\d+)\) If (.*), record (.*)\.", r"(\d+)\) Record (.*) when (.*)\."
    ) if en else (
        r"(\d+)\) Якщо (.*), запишіть (.*)\.", r"(\d+)\) Запишіть (.*) за наявності (.*)\."
    )
    rules = []
    for number, row in enumerate(middle, 1):
        forward = re.fullmatch(patterns[0], row)
        reverse = re.fullmatch(patterns[1], row)
        if forward:
            offset, raw, target = forward.groups()
        elif reverse:
            offset, target, raw = reverse.groups()
        else:
            raise ValueError(f"unreadable rule: {row}")
        prefix = "not " if en else "не "
        target = "-" + target[len(prefix):] if target.startswith(prefix) else target
        operands = tuple(re.findall(ATOM, raw))
        if int(offset) != number or not operands or not re.fullmatch("-?" + ATOM, target):
            raise ValueError("bad graph clause")
        rules.append((operands, target))
    if len(facts) != 2 or len(rules) < 5:
        raise ValueError("missing graph data")
    return facts, rules, query, lang


def generate():
    rng = random.Random(729618)
    seen = set()
    for split, names in FAMILIES.items():
        for family in names:
            count = 48 if split == "train" else 30
            for index in range(count):
                dag = shape(rng, split)
                key = tuple(sorted(dag))
                while key in seen:
                    dag = shape(rng, split)
                    key = tuple(sorted(dag))
                seen.add(key)
                for row, answer, metadata in world_rows(split, family, index, dag, rng):
                    yield split, row, answer, metadata
