"""Keep the original public boxes. Match the old train dose with new ordered pairs."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, product
import re

import lots  # renderer from reasoning-checked-20261220

FAMILY = "two-draw-lots"


def counts(n, a, b, first, second, back):
    for red in (a, b):
        u, v = ((red, n-red)[i] for i in (first, second))
        yield u, v-int(not back and first == second), n-int(not back)


def stats(r):
    """An ordered prior and likelihood ratio, invariant to common scaling."""
    n, a, b, p, _, q, _ = map(int, re.findall(r"\d+", r["problem"]))
    post = Q(r["answer_exact"])
    return (Q(p, 10), post*q / ((1-post)*p)), post


def posterior_rows(data):
    return [r for r in data if r["family"] == FAMILY and r["query"] == "posterior"]


def overlap(data, dev):
    held = list(map(stats, posterior_rows(dev)))
    train = list(map(stats, posterior_rows(data)))
    keys = {k for k, _ in train}
    values = {v for _, v in train}
    return dict(held=len(held), same_update=sum(k in keys for k, _ in held),
                same_value=sum(v in values for _, v in held),
                same_or_swapped_value=sum(v in values or 1-v in values for _, v in held),
                shift=Counter("up" if v > p else "down" if v < p else "same" for (p, _), v in train))


def worlds(dev):
    # Keep complete mirrored pairs. Reject posterior matches even after swapping
    # the names of the boxes, a stronger condition than equal (prior, LR).
    forbidden = {v for r in posterior_rows(dev) for v in (Q(r["answer_exact"]), 1-Q(r["answer_exact"]))}
    for p in (2, 3, 4, 5, 7, 8):
        for neutral in (False, True):
            if neutral and p not in (3, 7):
                continue  # Other tenths already occur as public answers.
            pool = [(n, a, b) for n in range(11, 19) for a, b in combinations(range(2, n-1), 2)
                    if (a+b == n) == neutral]
            pool.sort(key=lambda x: sha256(str((x, p)).encode()).digest())
            needed = (14 if p == 3 else 13) if neutral else 18
            for n, a, b in pool:
                first = (needed+p) % 2
                def allowed(x, y, second, back):
                    u, v = (i*j for i, j, _ in counts(n, x, y, first, second, back))
                    return Q(p*u, p*u+(10-p)*v) not in forbidden
                if all(allowed(x, y, s, back) for (x, y), s, back in
                       product(((a, b), (b, a)), range(2), range(2))):
                    yield n, a, b, p, first
                    needed -= 1
                    if not needed:
                        break
            if needed:
                raise ValueError((p, neutral, needed))


def rows(dev):
    for n, a, b, p, first in worlds(dev):
        group = f"pair-{n}-{a}-{b}-{p}"
        for (x, y), second, back in product(((a, b), (b, a)), range(2), range(2)):
            mode = "return" if back else "aside"
            variant = f"{lots.COLORS['en'][first]}-{lots.COLORS['en'][second]}-{mode}"
            steps, likes = [], []
            for label, (i, j, d) in zip("AB", counts(n, x, y, first, second, back)):
                like = Q(i*j, n*d)
                likes.append(like)
                steps.append(f"P(E|{label}) = {i}/{n} × {j}/{d} = {like}.")
            u, v = likes
            total = (p*u+(10-p)*v)/10
            steps.append(f"P(E) = {p}/10 × {u} + {10-p}/10 × {v} = {total}.")
            post = p*u/(10*total)
            update = f" P(A|E) = ({p}/10 × {u}) / ({total}) = {post}."
            for lang in ("uk", "en"):
                facts, questions, why = lots.render(n, x, y, p, first, second, back, lang)
                for i, query in enumerate(("predictive", "posterior")):
                    yield dict(id=f"{group}-{x}-{variant}-{lang}-{query}", group_id=group,
                               family=FAMILY, split="train_candidate", topic="probability",
                               variant=variant, language=lang, query=query, problem=f"{facts} {questions[i]}",
                               answer=" ".join([why, *steps]) + (update if i else ""),
                               answer_exact=str(post if i else total))
