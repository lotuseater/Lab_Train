"""Bayes with a partially copied observation and a sign-dependent recording process."""
from fractions import Fraction as F
from itertools import product


def rows():
    # Equal recording rates make C irrelevant. Hold out A rate pairs across every C and prior.
    # Keep BOTH A signs, the entire recording table and both copying regimes together.
    for p, sa, fa, sb, fb in product((2, 5, 8), (6, 7, 8), (1, 3), (7, 9), (2, 4)):
        group = f"record-{p}-{sa}-{fa}-{sb}-{fb}"
        split = "public_dev" if (sa, fa) in {(6, 3), (8, 1)} else "train_candidate"
        for sign, copy, pos, neg in product((0, 1), (0, 5), (2, 8), (2, 8)):
            variant = f"{sign}-{copy}-{pos}-{neg}"
            symbol = "+" if sign else "−"
            steps, likelihoods = [], []
            for label, a, b in (("D", sa, sb), ("¬D", fa, fb)):
                a = F(a if sign else 10-a, 10)
                rate = F(copy, 10) * sign + F(10-copy, 10) * F(b, 10)
                missing = rate * F(10-pos, 10) + (1-rate) * F(10-neg, 10)
                likelihoods.append(a * missing)
                steps.extend([
                    f"P(B+|A{symbol},{label}) = {copy}/10 × {sign} + {10-copy}/10 × {b}/10 = {rate}.",
                    f"P(M|A{symbol},{label}) = {rate} × {10-pos}/10 + {1-rate} × {10-neg}/10 = {missing}.",
                    f"P(A{symbol},M|{label}) = {a} × {missing} = {a*missing}."])
            u, v = likelihoods
            posterior = p*u / (p*u + (10-p)*v)
            steps.append(f"P(D|A{symbol},M) = ({p} × {u}) / ({p} × {u} + {10-p} × {v}) = {posterior}.")
            for lang in ("en", "uk"):
                if lang == "en":
                    problem = (
                        f"A part has a defect D with probability {p}/10. Given defect status, tests A and C "
                        f"are independent. With and without a defect, respectively, their positive rates are "
                        f"A: {sa}/10 and {fa}/10, C: {sb}/10 and {fb}/10. An independent coin makes B copy A "
                        f"with probability {copy}/10. Otherwise B uses C. A logger records B based only on its sign, "
                        f"with probability {pos}/10 for B+ and {neg}/10 for B−. You observe A{symbol} and "
                        f"no record of B (M). Find the likelihood of both observations under D and under ¬D, "
                        "then the posterior probability of D. Show your work.")
                    why = ("Both signs have the same recording rate, so M adds no information." if pos == neg else
                           "Sum over both possible signs of B, weighting each by its chance of going unrecorded.")
                else:
                    problem = (
                        f"Імовірність дефекту D у деталі становить {p}/10. За відомого стану деталі тести A і C "
                        f"незалежні. Імовірності позитивного результату за наявності та відсутності дефекту "
                        f"становлять відповідно для A {sa}/10 і {fa}/10, для C {sb}/10 і {fb}/10. Незалежно від "
                        f"стану деталі й тестів, з імовірністю {copy}/10 для B беруть результат A, інакше — C. "
                        f"Імовірність запису B залежить лише від його знака й дорівнює {pos}/10 для B+ і "
                        f"{neg}/10 для B−. Спостерігаємо A{symbol} та відсутність запису B (M). Обчисліть імовірність "
                        "цих двох спостережень за умови D та за умови ¬D, а потім апостеріорну ймовірність D. "
                        "Покажіть обчислення.")
                    why = ("За обох знаків імовірність запису однакова, тому M не додає інформації." if pos == neg else
                           "Врахуємо обидва можливі знаки B. Імовірність кожного помножимо на ймовірність пропуску за цього знака.")
                yield dict(id=f"{group}-{variant}-{lang}", group_id=group, language=lang,
                           split=split, topic="probability", family="copy-then-record", variant=variant,
                           problem=problem, answer=" ".join([why, *steps]),
                           answer_exact=dict(given_defect=str(u), given_no_defect=str(v), posterior=str(posterior)))
