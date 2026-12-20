"""Fictional cards with preset modes and deterministic outcomes under either choice.

Each group contains two populations. The observable preset/win frequencies stay
fixed while wins in the other mode change. Keep all questions and languages in
a group together. Only the prompt and response are model text.
"""
from fractions import Fraction as F
from random import Random


def _pair_counts():
    """p and r are deck sizes by preset. a and b are wins under those presets.
    lo and hi change only the wins under the requested mode among the r cards.
    """
    rng = Random(12202026)
    observed, answers = set(), set()
    for i in range(144):
        for _ in range(2000):
            p, r = rng.randint(23, 97), rng.randint(23, 97)
            a = rng.randint(p//4, 3*p//4)
            b = rng.randint(r//4, 3*r//4)
            if i >= 108:
                a = 0
            if 120 <= i < 132:
                b = 0
            if i >= 132:
                p = 0
            n = p+r
            if a:
                # Straddle both the default win rate and the observed conditional.
                lo = rng.randint(2, min(b-1, (a*r-1)//p))
                hi = rng.randint(max(b, a*r//p)+1, r-2)
            else:
                lo, hi = sorted(rng.sample(range(2, r-1), 2))
            # Factor out deck replication and renaming. Also avoid repeating
            # any nontrivial answer (or its complement) in another group.
            key = tuple(sorted(((F(p,n), F(a,n)), (F(r,n), F(b,n)))))
            results = [F(a+lo,n), F(a+hi,n)]
            if a:
                results.extend((F(a,n), F(a,p), F(a,a+b)))
            canon = {min(x,1-x) for x in results}
            if key in observed or len(canon) != len(results) or canon & answers:
                continue
            observed.add(key)
            answers.update(canon)
            yield i, p, a, r, b, lo, hi
            break
        else:
            raise ValueError("no fresh card pair")


def _cells(mode, n, same, other, rng):
    # A fixed preset gives a 2×2 table of potential outcomes. Prefer positive
    # counts in all four cells whenever the margins allow it.
    low, high = max(0, same+other-n), min(same,other)
    both = rng.randint(low+1, high-1) if high-low >= 2 else low
    x, y = (same, other) if mode == "A" else (other, same)
    return [(mode, 1, 1, both), (mode, 1, 0, x-both),
            (mode, 0, 1, y-both), (mode, 0, 0, n-x-y+both)]


def _render(table, uk):
    if uk:
        intro = ("У грі навмання витягають одну картку з колоди. Кожна картка має однаковий шанс бути витягнутою. "
                 "Кожен рядок описує один тип карток. Результат 1 означає виграш, 0 — програш. "
                 "Якщо режим не змінюють, діє початковий режим картки.")
        header = "Кількість | Початковий режим | Результат у режимі A | Результат у режимі B"
    else:
        intro = ("A game draws one card uniformly from a deck. Each row describes one type of card. "
                 "The outcome is 1 for a win and 0 for a loss. Play uses the card’s preset mode "
                 "unless a mode is imposed.")
        header = "Count | Preset mode | Outcome in A | Outcome in B"
    data = [f"{n} | {label} | {x} | {y}" for label, x, y, n in table]
    return "\n".join([intro, header, *data])


def _work(summands):
    return " + ".join(map(str, summands)) + " = " + str(sum(summands)) + "."


def _questions(mode, uk):
    if uk:
        return {
            "joint": (f"Яка ймовірність того, що початковий режим — {mode} і гра в ньому дає виграш?",
                      "Враховуємо всі картки."),
            "win-given-mode": (f"Яка ймовірність виграшу в початковому режимі за умови, що цей режим — {mode}?",
                               f"Залишаємо тільки картки з початковим режимом {mode}."),
            "mode-given-win": (f"Яка ймовірність того, що початковий режим — {mode}, за умови виграшу в початковому режимі?",
                               "Залишаємо тільки картки, які дають виграш у своєму початковому режимі."),
            "impose": (f"Для кожної витягнутої картки примусово встановлюють режим {mode}. Яка ймовірність виграшу?",
                       "Враховуємо всі картки, незалежно від початкового режиму."),
        }
    return {
        "joint": (f"What is the probability that the preset is {mode} and the card wins in that preset mode?",
                  "Include every card."),
        "win-given-mode": (f"What is the probability of a win in the preset mode given that the preset is {mode}?",
                           f"Keep only cards whose preset is {mode}."),
        "mode-given-win": (f"What is the probability that the preset is {mode} given a win in the preset mode?",
                           "Keep only cards that win in their own preset mode."),
        "impose": (f"Force mode {mode} on every card drawn. What is the probability of winning?",
                   "Include every card regardless of its preset."),
    }


def rows():
    rng = Random(25122026)
    for i, p, a, r, b, lo, hi in _pair_counts():
        mode, other = "AB" if i % 2 else "BA"
        group = f"deck-{i:03d}"
        fixed = _cells(mode, p, a, rng.randint(0,p), rng)
        order = rng.sample(range(8), 8)
        for j, c in enumerate(rng.sample([lo, hi], 2)):
            cells = fixed + _cells(other, r, b, c, rng)
            table = [cells[k] for k in order]
            total = [p, r]
            joint = [row[-1] for row in fixed if row[1 if mode == "A" else 2]]
            switched = [row[-1] for row in cells[4:] if row[1 if mode == "A" else 2]]
            denominators = {"joint": total, "impose": total, "win-given-mode": [row[-1] for row in fixed],
                            "mode-given-win": [a, b]}
            for lang in ("en", "uk"):
                uk = lang == "uk"
                head = _render(table, uk)
                request = ("Покажи підрахунок і дай точну відповідь. Якщо ймовірність не визначена, поясни чому."
                           if uk else "Show the counts and give the exact answer. If undefined, explain why.")
                for task, (ask, why) in _questions(mode, uk).items():
                    denom = denominators[task]
                    if task == "impose":
                        label = f"Виграші в режимі {mode}" if uk else f"Wins in mode {mode}"
                        counts = joint + switched
                    else:
                        label = (f"Виграші з початковим режимом {mode}" if uk
                                 else f"Wins with preset {mode}")
                        counts = joint
                    bottom = "Кількість карток для розрахунку" if uk else "Eligible card count"
                    work = f"{why} {bottom} = {_work(denom)} {label} = {_work(counts)}"
                    if sum(denom):
                        raw = f"{sum(counts)}/{sum(denom)}"
                        reduced = str(F(sum(counts), sum(denom)))
                        result = f"P = {raw}." if raw == reduced else f"P = {raw} = {reduced}."
                    else:
                        result = ("Умова має нульову ймовірність. Умовна ймовірність не визначена."
                                  if uk else "The conditioning event has probability zero. The conditional probability is undefined.")
                    yield dict(topic="probability", family="preset-outcomes", group=group,
                               variant=f"world-{j}-{task}", lang=lang, prompt=f"{head}\n{ask} {request}",
                               response=f"{work} {result}")
