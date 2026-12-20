"""Ordered draws from one of two boxes. Emit one record per task and language."""
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product

COLORS = {"en": ("red", "blue"), "uk": ("червона", "синя")}


def render(n, a, b, p, first, second, replace, lang):
    x, y = (COLORS[lang][i] for i in (first, second))
    if lang == "uk":
        facts = (
            f"У кожній із двох коробок по {n} кульок. У коробці A червоних кульок {a}, "
            f"у коробці B — {b}. Усі інші кульки сині. Обирають одну коробку — A з імовірністю "
            f"{p}/10 або B з імовірністю {10-p}/10. З неї двічі витягають по одній кульці. "
            "Щоразу всі кульки в коробці мають однакові шанси бути витягнутими. "
            + ("Перед другим витягуванням першу кульку повертають у коробку." if replace
               else "Першу кульку відкладають до кінця досліду.")
        )
        questions = (
            f"Яка ймовірність, що перша кулька — {x}, а друга — {y}?",
            f"Перша кулька {x}, друга — {y}. Яка ймовірність того, що обрали коробку A?",
        )
        why = ("Після повернення кульки склад коробки той самий." if replace else
               "Для другого витягування зменшуємо на одиницю "
               + ("і загальну кількість кульок, і кількість кульок потрібного кольору."
                  if first == second else "лише загальну кількість кульок, бо колір інший."))
        why += " Позначимо через E задану послідовність кольорів."
    else:
        facts = (
            f"Each of two boxes holds {n} beads. Box A has {a} red beads and box B has {b} "
            f"red beads. All other beads are blue. Choose one box, A with probability {p}/10 "
            f"or B with probability {10-p}/10. Draw two beads from that box one at a time. "
            "Each draw is uniform over the beads currently in the box. "
            + ("Return the first bead before the second draw." if replace
               else "Set the first bead aside until the experiment ends.")
        )
        questions = (
            f"What is the probability that the first bead is {x} and the second is {y}?",
            f"The first bead is {x} and the second is {y}. What is the probability that box A was chosen?",
        )
        why = ("Returning the first bead restores the original counts." if replace else
               "For the second draw, subtract one from "
               + ("both the total and the count of the requested color."
                  if first == second else "the total only, since the requested color changes."))
        why += " Let E denote the specified color sequence."
    return facts, questions, why


def worlds():
    # Alternate colors in a reproducible shuffle, keeping the swapped boxes together.
    for n in range(6, 11):
        pairs = product(combinations(range(2, n-1), 2), (2, 5, 8))
        shuffled = sorted(pairs, key=lambda pair: sha256(str((n, pair)).encode()).digest())
        for i, ((a, b), p) in enumerate(shuffled):
            first = (i+n) % 2
            yield n, a, b, p, first
            yield n, b, a, p, first


def rows():
    for n, a, b, p, first in worlds():
        group = f"lots-{n}-{a}-{b}-{p}"
        for second, replace in product((0, 1), (False, True)):
            mode = "return" if replace else "aside"
            variant = f"{COLORS['en'][first]}-{COLORS['en'][second]}-{mode}"
            steps, likelihoods = [], []
            for box, red in (("A", a), ("B", b)):
                counts = (red, n-red)
                u = counts[first]
                v = counts[second] - int(not replace and first == second)
                d = n if replace else n-1
                like = Fraction(u, n) * Fraction(v, d)
                steps.append(f"P(E|{box}) = {u}/{n} × {v}/{d} = {like}.")
                likelihoods.append(like)
            left, right = likelihoods
            joint = Fraction(p, 10) * left
            total = joint + Fraction(10-p, 10) * right
            post = joint / total
            steps.append(f"P(E) = {p}/10 × {left} + {10-p}/10 × {right} = {total}.")
            bayes = f" P(A|E) = ({p}/10 × {left}) / ({total}) = {post}."
            for lang in ("en", "uk"):
                facts, questions, why = render(n, a, b, p, first, second, replace, lang)
                work = " ".join([why, *steps])
                for i, query in enumerate(("predictive", "posterior")):
                    yield dict(
                        id=f"{group}-{variant}-{lang}-{query}", group_id=group,
                        topic="probability", family="two-draw-lots", variant=variant,
                        split="public_dev" if n == 8 else "train_candidate",
                        language=lang, query=query, order=0, problem=f"{facts} {questions[i]}",
                        answer=work + (bayes if i else ""), answer_exact=str(post if i else total),
                    )
