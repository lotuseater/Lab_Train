"""Original bilingual contrasts in mathematics and physics, with exact answers.

One group contains all variants of the same calculation and their translations.
The stable keys use the quadratic's absolute leading coefficient, the first
equation of a system, the unsigned coordinates up to permutation, or the
unordered pair of endpoint speeds. Keep whole groups together when splitting.
"""

from fractions import Fraction as F
from itertools import product


def pair(topic, family, key, variant, en, uk, why_en, why_uk, result):
    for lang, prompt, reason in (("en", en, why_en), ("uk", uk, why_uk)):
        yield dict(topic=topic, family=family, group=f"{family}-{key}",
                   variant=variant, lang=lang, prompt=prompt,
                   response=f"{reason} {result}".rstrip())


def curvature():
    # Use a different range from the 1..19 vertex-only exercises in science.py.
    # Rational slopes on Pythagorean triples give rational curvature off vertex.
    for k in range(20, 60):
        a = -k if k % 2 else k
        h = (1 if k % 4 < 2 else -1) * (1 + k % 5)
        c = 1 + k % 7
        u, v, w = ((3, 4, 5), (5, 12, 13), (8, 15, 17))[k % 3]
        sign = 1 if k % 5 < 2 else -1
        for variant, slope, norm in (("flat", F(0), F(1)),
                                     ("gentle", F(sign*u, v), F(w, v)),
                                     ("steep", F(-sign*v, u), F(w, u))):
            b = slope - 2*a*h
            f = f"y = {a}x² + ({b})x + {c}"
            result = (f"y′({h}) = {2*a} × ({h}) + ({b}) = {slope}, y″ = {2*a}. "
                      f"κ = |{2*a}|/(1 + ({slope})²)^(3/2) = {2*k}/({norm})³ = {2*k/norm**3}.")
            yield from pair(
                "mathematics", "graph-curvature", k, variant,
                f"Find the exact unsigned curvature of {f} at x = {h}. Show the derivatives.",
                f"Знайди точне значення кривини графіка {f} у точці x = {h}. Наведи похідні. Кривину вважай невід’ємною.",
                "The slope affects the denominator even when the second derivative is constant.",
                "Навіть за сталої другої похідної знаменник залежить від нахилу дотичної.",
                result)


def systems():
    for a, c in product(range(2, 10), (5, 7, 10, 13, 17)):
        b = 2 + (a + c) % 5
        shift = (1 if c % 2 else -1) * (1 + a % 4)
        change = (1 if a % 2 else -1) * (2 + c % 3)
        for variant, left, right in (("dependent", 0, 0),
                                     ("inconsistent", 0, shift),
                                     ("unique", change, shift)):
            equations = f"x + {a}y = {c}, {b}x + {a*b+left}y = {b*c+right}"
            en = f"Subtract {b} times the first equation from the second."
            uk = f"Помножимо перше рівняння на {b} і віднімемо результат від другого рівняння."
            if left:
                y = F(right, left)
                en += f" This gives {left}y = {right}. Substitute back for x."
                uk += f" Маємо {left}y = {right}. Підставимо знайдене значення y в перше рівняння."
                result = f"y = {y}, x = {c} − {a} × ({y}) = {c-a*y}."
            elif right:
                en += f" This gives the contradiction 0 = {right}. No solution."
                uk += f" Отримуємо суперечність 0 = {right}. Розв’язків немає."
                result = ""
            else:
                en += " The identity 0 = 0 leaves y free."
                uk += " Маємо тотожність 0 = 0, тож y можна вибрати довільно."
                result = f"(x, y) = ({c} − {a}t, t), t ∈ ℝ."
            yield from pair(
                "mathematics", "linear-systems", f"{a}-{c}", variant,
                f"Solve over the reals by elimination. Give all solutions of {equations}.",
                f"Методом виключення знайди всі дійсні розв’язки системи {equations}.",
                en, uk, result)


def rotations():
    for i, (p, q) in enumerate(product(range(21, 29), range(5))):
        # Disjoint from the older small-vector tasks, even up to symmetry.
        x, y = (-p if i % 3 else p), (-q if i % 2 else q)
        if i % 4 < 2:
            x, y = y, x
        a, b = i % 9 - 5, i % 7 - 2
        points = f"A = ({a}, {b}), B = ({a+x}, {b+y})"
        start_en = f"The x-axis points right and the y-axis up. Given {points}, let v = B − A. "
        start_uk = f"Вісь x спрямована праворуч, вісь y — вгору. Задано {points}, v = B − A. "
        for direction, turn_en, turn_uk in (
                ("cw", "clockwise", "за годинниковою стрілкою"),
                ("ccw", "counterclockwise", "проти годинникової стрілки")):
            for moving in ("vector", "axes"):
                if moving == "vector":
                    en = f"Rotate v by 90° {turn_en} with the axes fixed. What are its new components?"
                    uk = f"Поверни v на 90° {turn_uk}, залишаючи осі нерухомими. Які нові компоненти вектора?"
                    why_en = "Rotate the difference vector in the given direction."
                    why_uk = "Повертаємо вектор різниці в заданому напрямку."
                else:
                    en = f"Rotate the axes by 90° {turn_en} with v fixed. What are its components in the new basis?"
                    uk = f"Поверни осі на 90° {turn_uk}, залишаючи v нерухомим. Які компоненти вектора в новому базисі?"
                    why_en = "For a change of basis, apply the inverse rotation to the components."
                    why_uk = "За зміни базису до компонентів застосовуємо обернений поворот."
                positive = (direction == "ccw") == (moving == "vector")
                rule, answer = ("(−y, x)", (-y, x)) if positive else ("(y, −x)", (y, -x))
                yield from pair(
                    "physics", "frame-rotation", f"{p}-{q}", f"{moving}-{direction}",
                    start_en + en, start_uk + uk, why_en, why_uk,
                    f"v = ({x}, {y}). (x, y) ↦ {rule}, v′ = {answer}.")


def motion():
    for i, (p, gap) in enumerate(product(range(2, 10), range(5))):
        q = p + gap
        u, v = (p, q) if i % 2 else (q, p)
        sign = 1 if i % 4 < 2 else -1
        u *= sign
        t = 3 + (p + 2*gap) % 8
        for variant, w in (("steady-sign", sign*v), ("reversal", -sign*v)):
            dx = F(t*(u+w), 2)
            formula = f"Δx = ({u} + ({w})) × {t}/2 = {dx} m."
            if u*w < 0:
                stop = F(t*u, u-w)
                first, last = abs(u)*stop/2, abs(w)*(t-stop)/2
                en = f"Velocity crosses zero at t = {stop} s. Add the two triangle areas under the speed graph."
                uk = f"У момент t = {stop} с напрямок руху змінюється. Додаємо площі двох трикутників під графіком модуля швидкості."
                length = f"s = {first} + {last} = {first+last} m."
            else:
                en = "The velocity keeps its sign. The distance equals the magnitude of the displacement."
                uk = "Знак проєкції швидкості не змінюється. Шлях дорівнює модулю переміщення."
                length = f"s = |Δx| = {abs(dx)} m."
            yield from pair(
                "physics", "travel-distance", f"{p}-{q}", variant,
                f"A cart moves on a line with constant acceleration. Its signed velocity is {u} m/s initially and {w} m/s after {t} s. Find the signed displacement and the distance traveled over this interval.",
                f"Візок рухається вздовж осі x зі сталим прискоренням. Проєкція швидкості спочатку становить {u} м/с, а через {t} с становить {w} м/с. Знайди проєкцію переміщення та пройдений шлях за цей час.",
                en, uk, f"{formula} {length}")


def rows():
    yield from curvature()
    yield from systems()
    yield from rotations()
    yield from motion()
