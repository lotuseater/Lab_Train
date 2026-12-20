"""Clarify symbolic mechanics questions and contrast limits and torque equilibria."""
from fractions import Fraction as F
from math import gcd
from random import Random
import json

SOURCE = "results/coordinator-20261114/newhope-joint-reuse-r5/symbolic.rows.jsonl"


def repair(row):
    """Match the old givens and full worked result before replacing any text."""
    if (row.get("topic") != "physics" or row.get("source") != SOURCE
            or row.get("split") != "train" or row.get("fact_namespace") != "math-train-20261111"
            or row.get("language") not in ("uk", "en")
            or row.get("fact_group") not in ("F1", "F3", "F4", "F5", "F6")):
        return None
    data = json.loads(row["fact_key"])
    if any(type(v) != int or v <= 0 for v in data.values()):
        return None
    a, b, c, d = (data.get(name) for name in "abcd")
    family = row["fact_group"]
    if family == "F1":
        old = f"v(t)={a} m/s; t=0..{b} s; s=? m"
        result = f"{a*b} m"
        work = f"s = v * t = {a} * {b} = {result}"
        en = (f"A cart travels at a constant speed of {a} m/s for {b} s. "
              "How far does it travel in metres?")
        uk = (f"Візок рухається зі сталою швидкістю {a} м/с протягом {b} с. "
              "Який шлях у метрах він долає за цей час?")
    elif family == "F3":
        old = f"v_0={a} m/s; a={c} m/s^2; t={b} s; v(t)=? m/s"
        result = f"{a+c*b} m/s"
        work = f"v = v₀ + a * t = {a} + {c} * {b} = {result}"
        en = (f"Along the x-axis, a cart has initial velocity {a} m/s and constant acceleration "
              f"{c} m/s². Find the x-component of its velocity after {b} s in m/s.")
        uk = (f"Проєкція початкової швидкості візка на вісь x дорівнює {a} м/с, а проєкція "
              f"прискорення стала й дорівнює {c} м/с². Знайди проєкцію швидкості на цю вісь "
              f"через {b} с у метрах за секунду.")
    elif family == "F4":
        old = f"A=({a},{b}) m; B=({c},{d}) m; B-A=? m"
        result = f"({c-a},{d-b}) m"
        work = f"B - A = ({c} - {a}, {d} - {b}) m"
        en = (f"In a Cartesian plane, an object starts at A = ({a}, {b}) m and ends at "
              f"B = ({c}, {d}) m. Give the displacement vector (Δx, Δy) in metres.")
        uk = (f"У декартовій системі координат початкове положення тіла — A = ({a}, {b}) м, "
              f"а кінцеве — B = ({c}, {d}) м. Знайди вектор переміщення (Δx, Δy) у метрах.")
    elif family == "F5":
        old = f"m={a} kg; a={c} m/s^2; F=? N"
        result = f"{a*c} N"
        work = f"F = m * a = {a} * {c} = {result}"
        en = (f"In an inertial frame, a body of constant mass {a} kg has acceleration of magnitude "
              f"{c} m/s². Find the magnitude of the net force in newtons.")
        uk = (f"В інерціальній системі відліку тіло сталої маси {a} кг рухається з прискоренням, "
              f"модуль якого становить {c} м/с². Знайди модуль рівнодійної сил у ньютонах.")
    else:
        old = f"F_1={a} N; l_1={c} m; l_2={d} m; F_1*l_1=F_2*l_2; F_2=? N"
        result = f"{F(a*c,d)} N"
        work = f"F₂ = F₁ * l₁ / l₂ = {a} * {c} / {d} = {result}"
        en = (f"A weightless horizontal lever balances on a frictionless pivot. Two forces act "
              f"vertically downwards, F₁ = {a} N at {c} m to the left of the pivot and F₂ at {d} m "
              "to its right. There are no other loads. Find the magnitude of F₂ in newtons.")
        uk = (f"Невагомий горизонтальний важіль перебуває в рівновазі на опорі без тертя. Дві сили "
              f"спрямовані вертикально вниз. Сила F₁ = {a} Н прикладена на відстані {c} м ліворуч "
              f"від опори, а сила F₂ — на відстані {d} м праворуч. Інших навантажень немає. "
              "Знайди модуль сили F₂ у ньютонах.")
    prompt, label = (uk, "Відповідь") if row["language"] == "uk" else (en, "Answer")
    if row["prompt"] != f"{old}\n{label}: ?" or row["response"] != f"{work}\n{label}: {result}":
        return None
    return f"{prompt}\n{label}: ?", row["response"], "describe-"+family.lower()


def _quadratic(a, b, c, var):
    text = f"{a}{var}²"
    for n, suffix in ((b, var), (c, "")):
        if n:
            text += f" {'+' if n > 0 else '-'} {abs(n)}{suffix}"
    return text


def _limits():
    rng = Random(120206)
    centers = [i for i in range(-18, 19) if i]
    rng.shuffle(centers)
    for i, x in enumerate(centers):
        a = (-1 if i % 2 else 1) * (i+2)
        b = (-1 if i % 4 < 2 else 1) * rng.randint(2, 12)
        c = (-1 if i % 6 < 3 else 1) * rng.randint(1, 15)
        for power in (1, 2):
            for j, (s, t) in enumerate(((b, 0), (0, 0), (b, c))):
                # Keep the root candidate and leading coefficient fixed, expand before display.
                num = _quadratic(a, s-2*a*x, a*x*x-s*x+t, "x")
                shift = f"x {'-' if x > 0 else '+'} {abs(x)}"
                den = f"({shift})" + ("²" if power == 2 else "")
                given = f"f(x) = ({num})/{den}."
                work = f"h = {shift}. f(x) = ({_quadratic(a, s, t, 'h')})/h{'²' if power == 2 else ''}."
                if t or (power == 2 and s):
                    coef = t or s
                    order = power if t else 1
                    leading = f"{coef}/h" + ("²" if order == 2 else "")
                    en = f"As h tends to zero, the dominant term is {leading}."
                    uk = f"Коли h прямує до нуля, визначальним є доданок {leading}."
                    right = "+∞" if coef > 0 else "−∞"
                    left = right if order == 2 else ("−∞" if coef > 0 else "+∞")
                else:
                    factor = "h²" if power == 2 else "h"
                    en = f"Cancel {factor} for h ≠ 0, then set h = 0 in the simplified expression."
                    uk = f"За h ≠ 0 скоротимо дріб на {factor}, потім підставимо h = 0 у спрощений вираз."
                    left = right = str(a if power == 2 else s)
                for lang in ("en", "uk"):
                    if lang == "en":
                        prompt = (f"{given} Find the left, right and two-sided limits at x = {x}. "
                                  "Allow infinite limits. Show why each limit exists or fails to exist.")
                        answer = (f"{work} {en} Left limit = {left}. Right limit = {right}. "
                                  + (f"Two-sided limit = {left}." if left == right else
                                     "The one-sided limits differ, so the two-sided limit does not exist."))
                    else:
                        prompt = (f"{given} Знайди ліву, праву та двосторонню границі в точці x = {x}. "
                                  "Врахуй і нескінченні границі. Обґрунтуй існування або відсутність кожної.")
                        answer = (f"{work} {uk} Ліва границя = {left}. Права границя = {right}. "
                                  + (f"Двостороння границя = {left}." if left == right else
                                     "Односторонні границі різні, тому двосторонньої границі немає."))
                    yield dict(topic="mathematics", family="rational-limits", group=f"limit-{i}",
                               variant=f"power-{power}-case-{j}", lang=lang, prompt=prompt, response=answer)


def _moments():
    rng = Random(20837)
    pairs = [(l, r) for l in range(2, 16) for r in range(l+1, 18) if gcd(l,r) == 1]
    for i, (l, r) in enumerate(rng.sample(pairs, 36)):
        if i % 2:
            l, r = r, l
        d = rng.choice([n for n in range(1, 18) if n not in (l, r)])
        k = rng.randint(3, 10)
        a, b = r*k, l*k
        changed = b + (-1 if i % 4 < 2 else 1) * rng.randint(1, 5)
        for j, (force, x) in enumerate(((b, 0), (b, d if i % 2 else -d), (changed, 0),
                                         (changed, -d), (changed, d))):
            known = l*a-r*force
            work = f"({l} × {a} − {r} × {force}) + ({x})F = 0. "
            if x:
                result = F(-known, x)
                en = uk = f"F = ({-known})/({x}) = {result} N."
            elif known:
                en = f"The known torque is {known} N·m and F has zero lever arm. No solution."
                uk = f"Момент заданих сил дорівнює {known} Н·м, а плече сили F нульове. Розв’язку немає."
            else:
                en = "The known torques cancel and F has zero lever arm. Every real F works."
                uk = "Моменти заданих сил взаємно компенсуються, а плече сили F нульове. Підходить будь-яке дійсне F."
            for lang in ("en", "uk"):
                if lang == "en":
                    prompt = ("A weightless horizontal bar lies along the x-axis, positive to the right. "
                              "A hinge at x = 0 supplies any reaction force but no torque. Downward forces "
                              f"of {a} N at x = -{l} m and {force} N at x = {r} m act on it. A third vertical "
                              f"force F acts at x = {x} m, positive upwards. No other loads act. "
                              "Write the torque equation and find all signed values of F in newtons "
                              "that permit static equilibrium.")
                    answer = f"Take counterclockwise torque as positive. In N·m, {work}{en}"
                else:
                    prompt = ("Невагомий горизонтальний стрижень лежить уздовж осі x, спрямованої праворуч. "
                              "Шарнір у точці x = 0 може створити будь-яку силу реакції, але не створює моменту. "
                              f"Вертикально вниз діють дві сили — {a} Н у точці x = -{l} м і {force} Н у точці "
                              f"x = {r} м. Третя вертикальна сила F діє в точці x = {x} м. Додатний напрямок "
                              "для F — угору. Інших навантажень немає. Запиши рівняння моментів і знайди "
                              "всі значення F у ньютонах, за яких можлива статична рівновага.")
                    answer = ("Вважаємо додатним момент проти годинникової стрілки. "
                              f"У Н·м маємо {work}{uk.replace(' N.', ' Н.')}")
                yield dict(topic="physics", family="hinge-equilibrium", group=f"beam-{i}",
                           variant=f"load-{j}", lang=lang, prompt=prompt, response=answer)


def rows():
    yield from _limits()
    yield from _moments()
