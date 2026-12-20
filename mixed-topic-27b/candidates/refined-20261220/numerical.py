"""Exact bilingual examples. Group variations of one polynomial, resistor set,
map frame or dimensionless time step together, including both languages.
"""
from fractions import Fraction as F
from math import gcd
from random import Random
import json


def repair(r):
    """Unpack the F2 endpoint shorthand and specify the signed component in both languages."""
    if (r.get("split") != "train" or r.get("topic") != "physics" or r.get("fact_group") != "F2"
            or r.get("fact_namespace") != "math-train-20261111"
            or r.get("language") not in ("uk", "en")):
        return None
    fact = json.loads(r["fact_key"])
    a, b, t = fact["a"], fact["b"], fact["c"]
    uk = r["language"] == "uk"
    old = (f"Швидкість лінійно змінюється від {a} м/с до {b} м/с за {t} с. Знайди переміщення в метрах."
           if uk else f"linear v(t): (t/s,v/(m/s))=((0,{a}),({t},{b})); displacement=? m")
    label, unit = ("Відповідь", "м") if uk else ("Answer", "m")
    result = f"{F((a+b)*t, 2)} {unit}"
    response = f"Δx = (v₀ + v₁) * Δt / 2 = ({a} + {b}) * {t} / 2 = {result}\n{label}: {result}"
    if r["prompt"] != f"{old}\n{label}: ?" or r["response"] != response:
        return None
    new = (f"Тіло рухається вздовж осі x. Проєкція швидкості на цю вісь лінійно змінюється "
           f"від {a} м/с до {b} м/с за {t} с. Знайди проєкцію переміщення на вісь x за цей час у метрах."
           if uk else f"An object moves along the x-axis. Its x-velocity changes linearly "
           f"from {a} m/s to {b} m/s over {t} s. Find its signed displacement along x in metres.")
    return f"{new}\n{label}: ?", response, "clarify-signed-displacement"


def _pair(topic, family, key, variant, en, uk, answer_en, answer_uk):
    for lang, prompt, response in (("en", en, answer_en), ("uk", uk, answer_uk)):
        yield dict(topic=topic, family=family, group=f"{family}-{key}",
                   variant=variant, lang=lang, prompt=prompt, response=response)


def _projections():
    for k in range(2, 38):
        a = -k if k % 2 else k
        b, c = 5*k % 17 - 8, 3*k % 13 - 6
        f = f"f(x) = {a}x² + ({b})x + ({c})"
        for j, weight in enumerate(("1", "x", "x²")):
            s, t, u, v = (F(1, n) for n in range(j+1, j+5))
            y, z = a*u + b*t + c*s, a*v + b*u + c*t
            det = s*u - t*t
            m, d = (s*z - t*y)/det, (u*y - t*z)/det
            inner = f"⟨g,h⟩ = ∫₀¹ g(x)h(x)w(x) dx, w(x) = {weight}."
            work = (f"∫₀¹ xⁿ w(x) dx = 1/(n + {j+1}). "
                    f"{s}·d + {t}·m = {y}, {t}·d + {u}·m = {z}. "
                    f"det = {det}. d = {d}, m = {m}.")
            yield from _pair(
                "mathematics", "weighted-projection", k, f"weight-{j}",
                f"Find the orthogonal projection p(x) = d + mx of {f} onto span{{1,x}} "
                f"with {inner} Show the normal equations and give exact coefficients.",
                f"Знайди ортогональну проєкцію p(x) = d + mx функції {f} на лінійну оболонку "
                f"{{1,x}} зі скалярним добутком {inner} Запиши нормальні рівняння й точні коефіцієнти.",
                f"The residual f − p must be orthogonal to 1 and x. {work}",
                f"Різниця f − p має бути ортогональною до 1 та x. {work}")


def _resistors():
    rng = Random(203)
    for a in range(2, 11):
        for c in range(a+2, a+6):
            b = a + 1
            # Reorder the inputs to vary the special branch independently of resistance.
            x, y, z = rng.sample([a, b, c], 3)
            for variant, nodes, en, uk, formula, value in (
                ("chain", ("AC", "CD", "DB"),
                 "All three resistors are in series.", "Усі три резистори з’єднані послідовно.",
                 f"{x} + {y} + {z}", x+y+z),
                ("parallel", ("AB", "AB", "AB"),
                 "All three branches share both endpoints.", "Усі три гілки мають спільні кінцеві вузли.",
                 f"1/(1/{x} + 1/{y} + 1/{z})", 1/(F(1,x)+F(1,y)+F(1,z))),
                ("fork", ("AC", "CB", "CB"),
                 "The two C–B branches are in parallel. Add the A–C resistance in series.",
                 "Між C та B дві паралельні гілки. До їхнього еквівалентного опору додаємо опір ділянки A–C.",
                 f"{x} + 1/(1/{y} + 1/{z})", x+F(y*z, y+z)),
                ("triangle", ("AB", "AC", "CB"),
                 "The series path A–C–B is in parallel with the direct branch A–B.",
                 "Послідовна ділянка A–C–B з’єднана паралельно з прямою гілкою A–B.",
                 f"1/(1/{x} + 1/({y} + {z}))", F(x*(y+z), x+y+z)),
            ):
                parts = []
                for edge, r in zip(nodes, (x, y, z)):
                    p, q = rng.choice((edge, edge[::-1]))
                    parts.append(f"{p}–{q} = {r} Ω")
                rng.shuffle(parts)
                edges = ", ".join(parts)
                work = f"R = ({formula}) Ω = {value} Ω."
                yield from _pair(
                    "physics", "resistor-network", f"{a}-{b}-{c}", variant,
                    f"Each entry is a separate ideal resistor between the named nodes. {edges}. "
                    "Find the exact equivalent resistance between A and B. Explain how to combine the branches.",
                    f"Кожен запис задає окремий ідеальний резистор між указаними вузлами. {edges}. "
                    "Знайди точний еквівалентний опір між A та B. Поясни, як поєднано гілки.",
                    f"{en} {work}", f"{uk} {work}")


def _maps():
    for k in range(36):
        s = 3 + k % 7
        # Distinct unordered dimensions in original pixel-scale metres.
        w, h = 5+k//6, 11+k%6
        if k % 2:
            w, h = h, w
        px, py = s*w, s*h
        for variant, sx, sy in (("uniform", 2, 2), ("wide", 3, 2), ("tall", 2, 3)):
            width, height = F(px, s*sx), F(py, s*sy)
            en = (f"In a drone simulator, an overhead park map starts at {s} px/m on both axes. "
                  f"The display multiplies horizontal lengths by {sx} and vertical lengths by {sy}. "
                  f"An axis-aligned rectangular flower bed measures {px} × {py} px (width × height) on the display. "
                  "Find its width, height and area in the virtual park. Use exact values.")
            uk = (f"У симуляторі дрона на плані парку початковий масштаб уздовж обох осей становить {s} пкс/м. "
                  f"На екрані горизонтальні відрізки збільшено в {sx} рази, а вертикальні — у {sy} рази. "
                  f"Прямокутна клумба зі сторонами вздовж осей має на екрані розміри {px} × {py} пкс "
                  "(ширина × висота). Обчисли без округлення ширину, висоту й площу клумби у віртуальному парку.")
            work = (f"W = {px}/({s} × {sx}) = {width} m, H = {py}/({s} × {sy}) = {height} m. "
                    f"S = W × H = {width*height} m².")
            yield from _pair(
                "drone-navigation", "virtual-map-scale", f"{min(w,h)}-{max(w,h)}", variant, en, uk,
                f"Divide each pixel dimension by its own display scale. {work}",
                "Ділимо кожен розмір у пікселях на відповідний екранний масштаб. " + work.replace(" m", " м"))


def _decay():
    ratios = [F(p,q) for q in range(1, 7) for p in range(1, 3*q+1) if gcd(p,q) == 1]
    for i, z in enumerate(ratios):
        k, h, x = z.numerator, F(1,z.denominator), (2+i%7)*(-1 if i%2 else 1)
        for variant, en, uk, step, expr, r in (
            ("forward", "forward Euler", "явний метод Ейлера", "−z xₙ", "1 − z", 1-z),
            ("backward", "backward Euler", "неявний метод Ейлера", "−z xₙ₊₁", "1/(1 + z)", 1/(1+z)),
            ("trapezoid", "the trapezoidal rule", "метод трапецій",
             "−z (xₙ + xₙ₊₁)/2", "(2 − z)/(2 + z)", (2-z)/(2+z)),
        ):
            model = f"x′ = −{k}x, x₀ = {x}, h = {h}."
            work = (f"z = {k} × ({h}) = {z}. xₙ₊₁ − xₙ = {step}. "
                    f"r = {expr} = {r}. x₁ = {x*r}, x₂ = {x*r*r}.")
            if abs(r) < 1:
                en_end = "|r| < 1, so xₙ tends to zero."
                uk_end = "|r| < 1, тому xₙ прямує до нуля."
            elif abs(r) == 1:
                en_end = "r = −1, so the sign alternates at constant magnitude. There is no decay."
                uk_end = "r = −1, тому знак чергується, а модуль сталий. Збіжності до нуля немає."
            else:
                en_end = "|r| > 1, so the magnitude grows without bound."
                uk_end = "|r| > 1, тому модуль необмежено зростає."
            yield from _pair(
                "flight-simulation", "display-decay", f"{k}-{z.denominator}", variant,
                f"In a flight simulator, a display offset follows {model} Apply {en} with fixed step h. "
                "Find the step multiplier r, x₁ and x₂ exactly. Does the numerical sequence tend to zero?",
                f"У симуляторі польоту зміщення позначки на екрані описує модель {model} Застосуй {uk} "
                "зі сталим кроком h. Знайди точні значення множника кроку r, x₁ та x₂. "
                "Чи прямує числова послідовність до нуля?",
                f"Write the update as xₙ₊₁ = r xₙ. {work} {en_end}",
                f"Запишемо крок у вигляді xₙ₊₁ = r xₙ. {work} {uk_end}")


def rows():
    yield from _projections()
    yield from _resistors()
    yield from _maps()
    yield from _decay()
