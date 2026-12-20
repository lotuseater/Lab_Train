"""Exact checks for the ten non-network probability families of worked-v2.

Read the entire question, including the event and the sampling instruction.
Rebuild all intermediate claims and the final answer without using metadata,
the stored answer, or the original generation code.
"""
from fractions import Fraction
from math import comb, gcd
import re


OLD_QUESTION = "Яка ймовірність, що посилка в папері з A?"
NEW_QUESTION = ("Відомо, що посилку загорнуто в папір. "
                "Яка ймовірність, що вона надійшла з крамниці A?")


def _read(text, form):
    # Each @ is exactly one bounded integer, never an arbitrary expression.
    pattern = re.escape(form).replace("@", r"(0|[1-9][0-9]?)")
    match = re.fullmatch(pattern, text)
    if match is None:
        raise ValueError("unexpected probability prompt")
    return tuple(map(int, match.groups()))


def _require(condition):
    if not condition:
        raise ValueError("inconsistent probability parameters")


def _ratio(a, b):
    divisor = gcd(a, b)
    return a // divisor, b // divisor


def _symbolic(family, uk, text):
    label = "\nВідповідь: " if uk else "\nAnswer: "

    def read(form):
        return _read(text, form + label + "?")

    if family == "mt-P1":
        intro = ("Усі елементарні події рівноймовірні. " if uk else
                 "Assume all outcomes in the sample space are equally likely. ")
        n, k = read(intro + "Omega={1,...,@}; E={1,...,@}; P(E)=?")
        _require(1 <= k <= n)
        key, value = (n, k), Fraction(k, n)
        steps = f"{k} / {n} = {value}"
    elif family == "mt-P2":
        n, k, a = read("C(@,@) * @ = ?")
        _require(k <= n)
        choices = comb(n, k)
        key, value = (n, min(k, n - k), a), choices * a
        steps = f"C({n},{k}) = {choices}; {choices} * {a} = {value}."
    elif family == "mt-P3":
        a, b = read("urn: A=@; B=@; replacement=0; P(A_1 & A_2)=?")
        n = a + b
        _require(n >= 2 and a > 0)
        key, value = (a, b), Fraction(comb(a, 2), comb(n, 2))
        steps = f"{a} / {n} * {a-1} / {n-1} = {value}"
    elif family == "mt-P4":
        a, b, c, d = read("X=(@,@); counts=(@,@); E[X]=?")
        _require(c > 0 and d > 0)
        value = Fraction(a * c + b * d, c + d)
        if a == b:
            key = (a,)
        else:
            (x, i), (y, j) = sorted(((a, c), (b, d)))
            key = (x, y, *_ratio(i, j))
        steps = f"({a} * {c} + {b} * {d}) / ({c} + {d}) = {value}"
    elif family == "mt-P5":
        key = read("N(H & E)=@; N(~H & E)=@; N(H & ~E)=@; N(~H & ~E)=@; P(H|E)=?")
        a, b, _, _ = key
        _require(a + b > 0)
        key = _ratio(a, b)  # Only the two E counts enter the conditional probability.
        value = Fraction(a, a + b)
        steps = f"{a} / ({a} + {b}) = {value}"
    elif family == "mt-P6":
        n, q, k = read("X~Binomial(n=@,p=1/@); P(X=@)=?")
        _require(k <= n and q >= 2)
        key = (n, q, k)
        value = Fraction(comb(n, k) * (q-1)**(n-k), q**n)
        steps = f"C({n},{k}) * (1/{q})^{k} * ({q-1}/{q})^{n-k} = {value}."
    else:
        raise ValueError("unknown probability family")
    return key, steps + label + str(value)


def _solve(row):
    if (not isinstance(row, dict) or row.get("topic") != "probability"
            or row.get("lang") not in ("en", "uk")
            or not all(isinstance(row.get(k), str) for k in ("family", "prompt"))):
        raise ValueError("invalid probability row")
    family, text, uk = row["family"], row["prompt"], row["lang"] == "uk"
    if family == "chance-conditioning":
        if uk:
            suffix = NEW_QUESTION if text.endswith(NEW_QUESTION) else OLD_QUESTION
            a, n, b, m = _read(text, "Посилка надходить із крамниці A з імовірністю @/@ або з крамниці B "
                              "з імовірністю @/@. У крамниці A в папір загортають 75% посилок, у B — 25%. " + suffix)
            _require(n == m == a + b)
        else:
            a, n = _read(text, "A parcel comes from shop A with probability @/@, otherwise from B. "
                         "A uses paper wrapping 75% of the time and B 25%. Given paper, what is the probability it came from A?")
            b = n - a
        _require(a > 0 and b > 0)
        mass_a, mass_b = Fraction(a, n) * Fraction(3, 4), Fraction(b, n) * Fraction(1, 4)
        result = f"{3*a}/({3*a} + {b}) = {mass_a / (mass_a + mass_b)}."
        prefix = (f"Початкове відношення шансів {a}:{b} множимо на 3. Шукана ймовірність — " if uk else
                  f"Weight the prior odds {a}:{b} by the likelihood ratio 3. The posterior is ")
        return _ratio(a, b), prefix + result
    if family == "chance-expectation":
        a, b = _read(text, "Доставка триває @ хв з імовірністю 2/3, а в інших випадках — @ хв. "
                     "Який середній час очікування за такого розподілу? Чи може одна доставка тривати саме стільки?" if uk else
                     "A delivery takes @ minutes with probability 2/3 and @ minutes otherwise. "
                     "What is its expected duration, and is that a possible single delivery time?")
        mean = Fraction(2*a + b, 3)
        _require(min(a, b) < mean < max(a, b))
        end = ("хв. Ні, середнє лежить строго між двома можливими значеннями." if uk else
               "minutes. No, the mean lies strictly between the two possible times.")
        return (a, b), f"(2 × {a} + {b})/3 = {mean} {end}"
    if family == "chance-independence":
        n, a = _read(text, "Колесо має @ однакових секторів, з них позначено @. "
                     "Яка ймовірність потрапити в позначений сектор хоч раз за три незалежні обертання?" if uk else
                     "A spinner has @ equal sectors, @ marked. "
                     "In three independent spins, what is the probability of at least one marked result?")
        _require(0 < a < n)
        miss = f"{n-a}/{n}"
        value = Fraction(n**3 - (n-a)**3, n**3)
        prefix = (f"Імовірність промаху за одне обертання дорівнює {miss}. Тому відповідь — " if uk else
                  f"Each spin misses with probability {miss}. Subtract three misses from certainty to get ")
        return _ratio(a, n-a), f"{prefix}1 − ({miss})³ = {value}."
    if family == "chance-without-replacement":
        if uk:
            a, b = _read(text, "У колоді зелених карток — @, синіх — @. Навмання витягаємо дві без повернення. "
                         "Яка ймовірність, що кольори різні?")
            n = a + b
        else:
            n, a, b = _read(text, "Of @ cards, @ are green and @ blue. Draw two uniformly without replacement. "
                            "What is the chance of different colours?")
            _require(n == a + b)
        _require(a > 0 and b > 0)
        count = comb(n, 2)
        value = Fraction(2*a*b, n*(n-1))
        answer = (f"Серед C({n},2) = {count} рівноймовірних пар маємо {a*b} різноколірних. "
                  f"Імовірність дорівнює {value}." if uk else
                  f"There are {a*b} mixed pairs among C({n},2) = {count} equally likely pairs. "
                  f"The probability is {value}.")
        return tuple(sorted((a, b))), answer
    return _symbolic(family, uk, text)


def core_key(row):
    """Identify equivalent calculations independently of language or row ID."""
    key, _ = _solve(row)
    return (row["family"], *key)


def verify(row):
    """Raise ValueError unless the full worked answer matches its question."""
    _, expected = _solve(row)
    if row.get("answer") != expected:
        raise ValueError("incorrect probability solution")
