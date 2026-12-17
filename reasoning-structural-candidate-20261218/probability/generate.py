#!/usr/bin/env python3
"""Deterministic bilingual worked provenance candidate, JSONL on stdout."""
import itertools
from expansion import expansion_rows
import json
from fractions import Fraction as F

def oracle(p, s, f, copied):
    # Enumerate 10 equiprobable state draws and two 10-way coin draws.
    hist = [0, 0]
    for h, a, b in itertools.product(range(10), repeat=3):
        state = h < p
        rate = s if state else f
        if a < rate and (copied or b < rate):
            hist[state] += 1
    return F(sum(hist), 1000), F(hist[1], sum(hist))

def make_rows():
    for p, s, f in itertools.product(range(1, 9), range(5, 10), range(1, 5)):
        group = f"prov1-{p}-{s}-{f}"
        for copied, uk, reverse, reorder in itertools.product((False, True), repeat=4):
            n = 1 if copied else 2
            a, b = F(p, 10)*F(s, 10)**n, F(10-p, 10)*F(f, 10)**n
            joint, posterior = oracle(p, s, f, copied)
            assert (joint, posterior) == (a+b, a/(a+b))
            if uk:
                facts = [
                    f"Імовірність дефекту виробу: {p}/10.",
                    f"Датчик дає позитивний сигнал з імовірністю {s}/10 за наявності дефекту і {f}/10 без дефекту.",
                    "Другий запис є точною копією першого." if copied else
                    "Другий запис створює інший датчик із тими самими характеристиками; сигнали незалежні за фіксованого стану виробу.",
                ]
                q = ("Обидва записи позитивні. Яка тепер імовірність дефекту?" if reverse
                     else "Яка ймовірність, що обидва записи будуть позитивними?")
                premise = ("Збіг записів означає один позитивний сигнал." if copied
                           else "За фіксованого стану перемножуємо дві умовні ймовірності.")
                work = f"{premise} Спільна маса двох позитивних записів і дефекту: {p}/10 × ({s}/10)^{n} = {a}; без дефекту: {10-p}/10 × ({f}/10)^{n} = {b}. Загальна ймовірність: {joint}."
                if reverse:
                    work += f" За правилом Баєса: ({a}) / ({joint}) = {posterior}."
                answer = f"{work} Відповідь: {posterior if reverse else joint}."
            else:
                facts = [
                    f"The prior probability that an item has a defect is {p}/10.",
                    f"A sensor gives a positive signal with probability {s}/10 if defective and {f}/10 otherwise.",
                    "The second record is an exact copy of the first." if copied else
                    "The second record comes from an identical sensor whose signal is independent of the first conditional on the item's state.",
                ]
                q = ("Both records are positive. What is the posterior probability of a defect?" if reverse
                     else "What is the probability that both records are positive?")
                premise = ("The copied record supplies no second signal." if copied
                           else "Conditional on the item's state, multiply the two signal probabilities.")
                work = f"{premise} Joint mass with a defect: {p}/10 × ({s}/10)^{n} = {a}; without a defect: {10-p}/10 × ({f}/10)^{n} = {b}. Total positive-record probability: {joint}."
                if reverse:
                    work += f" Bayes' rule: ({a}) / ({joint}) = {posterior}."
                answer = f"{work} Answer: {posterior if reverse else joint}."
            if reorder:
                facts = [facts[1], facts[0], facts[2]]
            lang = "uk" if uk else "en"
            query = "posterior" if reverse else "predictive"
            variant = "copy" if copied else "independent"
            yield dict(id=f"{group}-{variant}-{lang}-{query}-{int(reorder)}", group_id=group,
                       problem=" ".join(facts + [q]), answer=answer, language=lang,
                       topic="probability", family="duplicate-vs-independent-sensor",
                       variant=variant, query=query, answer_exact=str(posterior if reverse else joint),
                       order=int(reorder), split="public_dev" if (p, s) in {(2, 7), (3, 8), (6, 6), (7, 9)} else "train_candidate")

def main():
    for row in itertools.chain(make_rows(), expansion_rows()):
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))

if __name__ == "__main__":
    main()

