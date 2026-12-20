"""Paired evidence problems with two observed bits and an unobserved source."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from random import Random

NAME = "reasoning-rebalanced-20261220"
FAMILY = "joint-evidence"
D = 16


def panels():
    """Fix the prior and first observation, then vary the second observation's table."""
    rng = Random(12022026)
    cases = list(product(range(3, 14, 2), range(2, 15), range(2, 15)))
    rng.shuffle(cases)
    seen, answers = set(), set()
    number = 0
    for a, x, y in cases:
        # A=1 has prior a/D. x and y refer to the observed value of B.
        key = min((a,x,y), (D-a,y,x))
        if x == y or key in seen:
            continue
        seen.add(key)
        # Avoid repeating any non-neutral posterior, including its complement.
        options = {-1:[], 0:[], 1:[]}
        for u, v in product(range(1, D), repeat=2):
            left, right = x*u, y*v
            if left != right:
                z = F(a*left, a*left+(D-a)*right)
                if z in answers or (D*z).denominator == 1:
                    continue
            options[(left > right) - (left < right)].append((u, v))
        if not all(options.values()):
            continue
        pair = [rng.choice(options[k]) for k in (-1, 1)]
        post = [F(a*x*u, a*x*u+(D-a)*y*v) for u,v in pair]
        if sum(post) == 1:
            continue
        for p in post:
            answers.update((p, 1-p))
        cells = [*pair, rng.choice(options[0]), (0,0), (0,rng.randrange(1,D)), (rng.randrange(1,D),0)]
        rng.shuffle(cells)
        target, b, c = (int(t) for t in f"{number%8:03b}")
        unused = [rng.choice((0,D)), rng.randrange(1,D)]
        rng.shuffle(unused)
        yield number, target, b, c, a, x, y, unused, cells
        number += 1
        if number == 120:
            return
    raise ValueError("too few distinct panels")


def problem(uk, target, b, c, a, x, y, unused, u, v):
    b1, b0 = (x,y) if b else (D-x,D-y)
    c11, c01 = (u,v) if c else (D-u,D-v)
    cs = (c11, unused[0], c01, unused[1]) if b else (unused[0], c11, unused[1], c01)
    intro = ("Симулятор генерує три біти в порядку A, B, C. Для кожного біта він незалежно "
             "вибирає одне з 16 рівноймовірних чисел від 1 до 16. Біт дорівнює 1, якщо число "
             "не перевищує порога для відповідного рядка, і 0 в іншому разі." if uk else
             "A simulator draws three bits in order A, B, C. For each bit it independently draws "
             "a uniform integer from 1 through 16. The bit is 1 if the draw is at most the "
             "threshold in the applicable row and 0 otherwise.")
    rules = [f"A | * | {a}", f"B | A=1 | {b1}", f"B | A=0 | {b0}"]
    for (i,j), t in zip(product((1,0), repeat=2), cs, strict=True):
        rules.append(f"C | A={i},B={j} | {t}")
    header = "Біт | Умова (* — завжди) | Поріг" if uk else "Bit | Condition (* means always) | Threshold"
    q = f"P(A={target} | B={b}, C={c})"
    ask = (f"Знайди {q}. Порахуй кількість трійок чисел для обох значень A. "
           "Якщо умова неможлива, поясни це. Інакше подай точний дріб, порівняй його "
           "з початковою ймовірністю та в останньому рядку запиши лише найближче до 8P "
           "ціле число. Якщо два числа однаково близькі, вибери більше." if uk else
           f"Find {q}. Count the compatible triples of draws for both values of A. "
           "If the evidence is impossible, explain why. Otherwise give the exact fraction, "
           "compare it with the prior and write only the nearest integer to 8P on the last line. "
           "Round exact ties up.")
    return "\n".join([intro,header,*rules,ask])+"\n"


def solution(uk, target, a, x, y, u, v):
    weights = [(D-a)*y*v, a*x*u]
    total = sum(weights)
    lines = [f"A=1: {a} × {x} × {u} = {weights[1]}",
             f"A=0: {D-a} × {y} × {v} = {weights[0]}"]
    if not total:
        lines.append("Жодна трійка не дає обох спостережень. Умовна ймовірність не визначена."
                     if uk else "No triple produces both observations. The conditional probability is undefined.")
    else:
        p = F(weights[target], total)
        prior = F(a if target else D-a, D)
        sign = ">" if p > prior else "<" if p < prior else "="
        label = "Порівняння з початковою ймовірністю" if uk else "Comparison with the prior"
        lines += [f"P = {weights[target]}/({weights[1]} + {weights[0]}) = {p}",
                  f"{label}: {p} {sign} {prior}", f"8P = {8*p}", str(int(8*p + F(1,2)))]
    return "\n".join(lines)


def rows():
    for i, target, b, c, a, x, y, unused, variants in panels():
        for u, v in variants:
            for lang in ("uk","en"):
                uk = lang == "uk"
                p = problem(uk,target,b,c,a,x,y,unused,u,v)
                digest = sha256(" ".join(p.lower().split()).encode()).hexdigest()
                yield dict(bank=NAME, id=FAMILY+"/"+digest, kind="probability", topic="probability",
                           family=FAMILY, cluster=f"{FAMILY}/{i:03d}", lang=lang,
                           split="train" if i < 96 else "dev-select", writer="program:"+FAMILY,
                           licence="lab-generated", source="evidence.py", pack_row_id=digest,
                           question_sha256=digest, prompt=p, answer=solution(uk,target,a,x,y,u,v))
