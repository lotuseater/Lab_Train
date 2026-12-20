"""Paired quantifier scope and negation over incomplete reading logs."""
from functools import lru_cache
from itertools import combinations, permutations
from random import Random

READERS = "ABCD"
STORIES = "12345"
LETTERS = "abcde"
ROW = tuple(31 << (5*i) for i in range(4))
COLUMN = tuple(sum(1 << (5*i+j) for i in range(4)) for j in range(5))
ALL = (1 << 20) - 1


def bits(indices):
    return sum(1 << i for i in indices)


def signature(known, choices):
    """For each scope, 0 never, 1 sometimes, 2 always."""
    every = shared = 0
    for added in choices:
        board = known | added
        every += all(board & row for row in ROW)
        shared += any(board & col == col for col in COLUMN)
    return tuple(int(x > 0) + int(x == len(choices)) for x in (every, shared))


def canonical(known, hidden):
    """Identify the same ternary table under independent row and column renaming."""
    cells = ["?" if hidden >> i & 1 else str(known >> i & 1) for i in range(20)]
    columns = [cells[j::5] for j in range(5)]
    return min(tuple(sorted("".join(c[i] for i in order) for c in columns))
               for order in permutations(range(4)))


@lru_cache(maxsize=1)
def tables():
    # Every swap changes BOTH verdicts. Each of the six logically possible
    # (every reader, shared story) verdict pairs occurs equally often.
    rng = Random(202612202)
    used, groups = set(), []
    for k in (2, 3):
        for start, end in (((2, 2), (0, 0)), ((2, 1), (1, 0)), ((2, 0), (1, 1))):
            needed = 16
            for _ in range(5000):
                if start == (2, 2):
                    anchor = rng.randrange(5)
                    extra = rng.sample([j for j in range(20) if j % 5 != anchor], 8)
                    known = COLUMN[anchor] | bits(extra[:3])
                    hidden = extra[3:]
                else:
                    sample = rng.sample(range(20), 12)
                    known, hidden = bits(sample[:7]), sample[7:]
                choices = [bits(t) for t in combinations(hidden, k)]
                if signature(known, choices) != start:
                    continue
                missing = bits(hidden)
                key = canonical(known, missing)
                if key in used:
                    continue
                ones = [1 << i for i in range(20) if known >> i & 1]
                zeros = [1 << i for i in range(20) if (ALL ^ known ^ missing) >> i & 1]
                swaps = [known ^ a ^ b for a in ones for b in zeros]
                rng.shuffle(swaps)
                for other in swaps:
                    if signature(other, choices) != end:
                        continue
                    twin = canonical(other, missing)
                    if twin in used or twin == key:
                        continue
                    pair = [known, other]
                    rng.shuffle(pair)
                    used.update((key, twin))
                    groups.append((k, tuple(hidden), tuple(pair)))
                    needed -= 1
                    break
                if not needed:
                    break
            if needed:
                raise ValueError("Insufficient distinct counterfactual pairs")
    rng.shuffle(groups)
    return tuple(groups)


# Each question has its exact negation in the same group.
QUESTIONS = (
    ("each", "Every reader read at least one story.",
     "Кожен читач прочитав принаймні одне оповідання.",
     "Every row needs a 1.", "У кожному рядку має бути одиниця."),
    ("empty", "At least one reader read no stories.",
     "Хоча б один читач не прочитав жодного оповідання.",
     "At least one row must contain only zeros.", "Потрібен хоча б один рядок із самих нулів."),
    ("common", "There is a story that all four readers read.",
     "Є оповідання, яке прочитали всі четверо читачів.",
     "At least one column must contain only ones.", "Потрібен хоча б один стовпець із самих одиниць."),
    ("missing", "No story was read by all four readers.",
     "Немає оповідання, яке прочитали б усі четверо читачів.",
     "Every column needs a 0.", "У кожному стовпці має бути нуль."),
)


def render(k, table, index, lang, yes, no):
    _, en, uk, why_en, why_uk = QUESTIONS[index]
    if lang == "en":
        intro = ("Four readers A–D and five stories 1–5. Rows represent readers and columns represent stories. "
                 "1 means the reader read the story, 0 means they did not. "
                 f"Replace exactly {k} of the letters a–e with 1 and the rest with 0.")
        task = (f"Claim: {en} List the sets of letters assigned 1 that make the claim true and those that "
                "make it false. End with __PROVED__ if always true, __DISPROVED__ if always false, "
                "or __UNKNOWN__ if both are possible.")
        why, pos, neg, none = why_en, "True", "False", "none"
    else:
        intro = ("Четверо читачів A–D і п’ять оповідань 1–5. Рядки відповідають читачам, стовпці — оповіданням. "
                 "1 означає, що читач прочитав оповідання, 0 — що не прочитав. "
                 f"Серед літер a–e вибери рівно {k} і заміни їх на 1, решту — на 0.")
        task = (f"Твердження: {uk} Перелічи набори літер, заміна яких на 1 робить твердження істинним, "
                "і набори, за яких воно хибне. Наприкінці вкажи __PROVED__, якщо воно завжди істинне, "
                "__DISPROVED__, якщо завжди хибне, або __UNKNOWN__, якщо можливі обидва варіанти.")
        why, pos, neg, none = why_uk, "Істинне", "Хибне", "немає"
    verdict = "__UNKNOWN__" if yes and no else "__PROVED__" if yes else "__DISPROVED__"
    answer = (f"{why} C(5,{k}) = {len(yes)+len(no)}. "
              f"{pos} ({len(yes)}): {', '.join(yes) or none}. "
              f"{neg} ({len(no)}): {', '.join(no) or none}. {verdict}")
    return f"{intro}\n{table}\n{task}", answer


def rows():
    for g, (k, hidden, pair) in enumerate(tables()):
        for v, known in enumerate(pair):
            cells = [str(known >> i & 1) for i in range(20)]
            for letter, i in zip(LETTERS, hidden):
                cells[i] = letter
            table = "  " + " ".join(STORIES) + "\n" + "\n".join(
                name+" "+" ".join(cells[5*i:5*i+5]) for i, name in enumerate(READERS))
            outcomes = {}
            for selected in combinations(range(5), k):
                board = known | bits(hidden[j] for j in selected)
                local = all(board & row for row in ROW)
                common = any(board & col == col for col in COLUMN)
                outcomes["".join(LETTERS[j] for j in selected)] = (local, not local, common, not common)
            for i, (form, *_) in enumerate(QUESTIONS):
                yes = [s for s, tests in outcomes.items() if tests[i]]
                no = [s for s, tests in outcomes.items() if not tests[i]]
                for lang in ("en", "uk"):
                    prompt, answer = render(k, table, i, lang, yes, no)
                    yield dict(topic="logic", family="quantifier-scope", group=f"reading-{g:03d}",
                               variant=f"table-{v}-{form}", lang=lang, prompt=prompt, response=answer)
