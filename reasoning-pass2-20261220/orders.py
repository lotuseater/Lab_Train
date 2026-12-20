"""Counterfactual schedules. Only the pinned slot changes within each quartet."""
from fractions import Fraction
from itertools import combinations
from random import Random


def schedules(domains, prefix=""):
    if len(prefix) == len(domains):
        yield prefix
        return
    for job, allowed in domains.items():
        if job not in prefix and len(prefix)+1 in allowed:
            yield from schedules(domains, prefix + job)


def obstruction(domains):
    # Certificate for the case with no valid ordering.
    for k in range(2, len(domains)+1):
        for subset in combinations(domains, k):
            slots = sorted(set().union(*(domains[j] for j in subset)))
            if len(slots) < k:
                return "".join(subset), ",".join(map(str, slots))
    raise ValueError("no obstruction")


def worlds(n, count):
    rng = Random(1631+n)
    jobs, slots = "ABCDEFG"[:n], list(range(1, n+1))
    seen = set()
    for _ in range(50000):
        x, y, fixed = rng.sample(jobs, 3)
        domains = {j: sorted(rng.sample(slots, rng.randint(2, min(4, n-1)))) for j in jobs}
        domains[fixed] = slots
        orders = list(schedules(domains))
        by_case = {}
        for s in rng.sample(slots, n):
            valid = [order for order in orders if order[s-1] == fixed]
            if len(valid) > 6:
                continue
            hits = sum(o.index(x) < o.index(y) for o in valid)
            case = "impossible" if not valid else "never" if not hits else "always" if hits == len(valid) else "sometimes"
            by_case[case] = (s, valid, hits)
        if len(by_case) != 4:
            continue
        key = tuple(sorted(tuple(v) for v in domains.values()))
        if key in seen:
            continue
        seen.add(key)
        yield jobs, domains, x, y, fixed, sorted(by_case.values())
        if len(seen) == count:
            return
    raise ValueError("insufficient quartets")


def rows():
    for n, count in ((5, 48), (6, 48), (7, 24)):
        for i, (jobs, domains, x, y, fixed, cases) in enumerate(worlds(n, count)):
            group = f"slots-{n}-{i:03d}"
            table = " ".join(f"{j}={','.join(map(str, d))}" for j, d in domains.items() if j != fixed)
            for s, valid, hits in cases:
                english = (f"Place each job in {jobs} once in slots 1 to {n}, one per slot. "
                           f"Allowed slots: {table}. Job {fixed} must occupy slot {s}. "
                           f"List all valid orders. If there are none, explain why. Otherwise choose one "
                           f"uniformly. Is {x} before {y} always, sometimes or never? Give the exact probability.")
                ukrainian = (f"Розмістіть кожне із завдань {jobs} рівно раз на позиціях від 1 до {n}, "
                             f"по одному на позицію. Дозволені позиції: {table}. Завдання {fixed} має "
                             f"посісти позицію {s}. Перелічіть усі допустимі порядки. Якщо їх немає, поясніть "
                             f"чому. Інакше виберіть один із них рівноймовірно. Чи стоїть {x} перед {y} "
                             f"завжди, інколи чи ніколи? Вкажіть точну ймовірність.")
                if valid:
                    p = Fraction(hits, len(valid))
                    en, uk = (("never", "ніколи") if not p else ("always", "завжди") if p == 1
                              else ("sometimes", "інколи"))
                    proof = f"{', '.join(valid)}. P({x}<{y}) = {hits}/{len(valid)} = {p}."
                    answers = f"Orders: {proof} Verdict: {en}.", f"Порядки: {proof} Висновок: {uk}."
                else:
                    subset, slots = obstruction({**domains, fixed: [s]})
                    answers = (f"Impossible. Jobs {subset} must fit into slots {{{slots}}}. "
                               "There are fewer available slots than jobs in this set. The probability is undefined.",
                               f"Неможливо. Завдання {subset} можна розмістити лише на позиціях {{{slots}}}. "
                               "Цих позицій менше, ніж завдань у наборі. Імовірність не визначена.")
                for lang, prompt, answer in zip(("en", "uk"), (english, ukrainian), answers):
                    yield dict(id=f"{group}-{s}-{lang}", group_id=group, family="slot-orders",
                               topic="logic", language=lang, split="public_dev" if n == 7 else "train_candidate",
                               problem=prompt, answer=answer, answer_exact=dict(total=len(valid), favorable=hits,
                               probability=str(p) if valid else None))
