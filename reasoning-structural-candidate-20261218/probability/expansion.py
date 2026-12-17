"""Additional exact synthetic graphs, preserving the original candidate."""
import itertools
from fractions import Fraction as F

FAMILIES = ("shared-channel", "serial-relay")
HELD = {(2, 7), (3, 8), (6, 6), (7, 9)}

def cells(p, s, f, k, family):
    # P(A+,B+ | state). The complementary cases for A- are handled
    # independently by the integer enumerator, not substituted here.
    def like(rate):
        a, t = F(rate, 10), F(k, 10)
        if family == "shared-channel":
            return a * (t + (1-t)*a)
        return a*t
    return F(p, 10)*like(s), F(10-p, 10)*like(f)

def enumerate_cells(p, s, f, k, family):
    counts = [0, 0]
    for hidden, signal, relay, second in itertools.product(range(10), repeat=4):
        defect = hidden < p
        rate = s if defect else f
        first = signal < rate
        if family == "shared-channel":
            last = first if relay < k else second < rate
        else:
            last = relay < (k if first else 10-k)
        if first and last:
            counts[defect] += 1
    return F(counts[1], 10000), F(counts[0], 10000)

def expansion_rows():
    for family, p, s, f in itertools.product(FAMILIES, range(1, 9), range(5, 10), range(1, 5)):
        group = f"prov2-{family}-{p}-{s}-{f}"
        for k in (2, 8):
            a, b = cells(p, s, f, k, family)
            assert (a,b) == enumerate_cells(p, s, f, k, family)
            joint, post = a+b, a/(a+b)
            for uk, reverse, order in itertools.product((False, True), repeat=3):
                if uk:
                    facts = [f"Імовірність дефекту партії: {p}/10.",
                             f"Звіт A позитивний з імовірністю {s}/10 за наявності дефекту і {f}/10 за його відсутності."]
                    if family == "shared-channel":
                        facts.append(f"З імовірністю {k}/10 звіт B копіює A; інакше B отримують незалежним повторним вимірюванням із тими самими характеристиками. Вибір джерела незалежний від стану й вимірювань.")
                        why = f"У кожному стані з імовірністю позитивного A, рівною q, маємо P(A+, B+ | стан) = q × ({k}/10 + {10-k}/10 × q)."
                    else:
                        facts.append(f"Звіт B формує ретранслятор: після позитивного A він дає позитивний B з імовірністю {k}/10, після негативного A — з імовірністю {10-k}/10. За фіксованого A його робота не залежить від стану партії.")
                        why = f"За фіксованого стану з імовірністю позитивного A, рівною q, добуток для A+ і B+ дорівнює q × {k}/10."
                    question = "A і B позитивні. Яка ймовірність дефекту?" if reverse else "Яка ймовірність двох позитивних звітів?"
                    work = f"{why} Внески зі станів із дефектом та без нього: {a} і {b}; їх сума: {joint}."
                    if reverse:
                        work += f" За Баєсом відношення внеску дефекту до суми становить ({a}) / ({joint}) = {post}."
                    answer = f"{work} Відповідь: {post if reverse else joint}."
                else:
                    facts = [f"A batch is defective with prior probability {p}/10.",
                             f"Report A is positive with probability {s}/10 if defective and {f}/10 otherwise."]
                    if family == "shared-channel":
                        facts.append(f"With probability {k}/10, B copies A; otherwise B uses an independent repeat measurement with the same conditional rates. The choice of source is independent of the state and measurements.")
                        why = f"For a state with P(A+) = q, the joint likelihood is q × ({k}/10 + {10-k}/10 × q)."
                    else:
                        facts.append(f"Report B is made by a relay: its probability of a positive report is {k}/10 after a positive A and {10-k}/10 after a negative A. Given A, the relay is independent of the batch state.")
                        why = f"For a state with P(A+) = q, the joint likelihood is q × {k}/10."
                    question = "Both A and B are positive. What is the probability of a defect?" if reverse else "What is the probability that both reports are positive?"
                    work = f"{why} The defective and nondefective joint masses are {a} and {b}, giving total {joint}."
                    if reverse:
                        work += f" Bayes' rule gives ({a}) / ({joint}) = {post}."
                    answer = f"{work} Answer: {post if reverse else joint}."
                if order:
                    facts = [facts[1], facts[0], facts[2]]
                lang, query = ("uk" if uk else "en"), ("posterior" if reverse else "predictive")
                variant = f"strength-{k}"
                yield dict(id=f"{group}-{variant}-{lang}-{query}-{int(order)}", group_id=group,
                           problem=" ".join(facts + [question]), answer=answer, language=lang,
                           topic="probability", family=family, variant=variant, query=query,
                           answer_exact=str(post if reverse else joint), order=int(order),
                           split="public_dev" if (p,s) in HELD else "train_candidate")
