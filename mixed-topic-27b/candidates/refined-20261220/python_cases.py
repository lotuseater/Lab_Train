"""New solutions for nine MBPP tasks (Austin et al. 2021, source label CC BY 4.0) and zip exercises."""

from hashlib import sha256


_SOURCE = ("results/coordinator-20261114/cpp-larger-fallback-prep-r1/"
           "pod-receipts/op06-python-tranche/out/rows-python.jsonl")
_PINS = {
    "mbpp-train-646": "c66e5b55feb688b52ce5acf774611b340010aac9d13bb53c90b5dd22d2cd150e",
    "mbpp-train-650": "a358063a7dc9586f1a9ffe43945fc81293029a30acf105ed01f18fe3644b4db6",
    "mbpp-train-677": "ce14cb772744b7d6def49b93b2f6ec5cbe1d7717362758b074affb60c001e0a2",
    "mbpp-train-826": "926be13886b2d219724d5efabdecda6d0e30f8f01ae3635c7a607b85e375ca36",
    "mbpp-train-850": "f398c4f6da99680a4843c000872369d5065027503e420efab5f39d0bb5c12aff",
    "mbpp-train-866": "47b00a5fd3d8ac422ee41b8201fb73c5f5302eec26b468a12e714d6ec3d3e848",
    "mbpp-train-891": "af658fe227595907d99159561bdc16a7d562e6326dc4aea25cada983a5e5df26",
    "mbpp-train-914": "b041a53f570cbdc282eff4b82e97ba9a7067b26ef8fa4ebe2b962aca5e1bfa7f",
    "mbpp-train-967": "0c08a22157b8338edd19fd47f10cce768094f05c9d27b9c68ae89bd6b77c02fa",
}

# Each replacement includes explicit input assumptions and a regression case.
_FIXES = {
    646: ("cube-oversize",
          "Implement No_of_cubes(N, K) for positive integers. Count all axis-aligned cubes of "
          "side K with integer-coordinate corners inside [0,N]³, allowing overlaps. "
          "For (5, 2) return 64 and for (2, 4) return 0.",
          """def No_of_cubes(N, K):
    starts_per_axis = max(0, N - K + 1)
    return starts_per_axis ** 3"""),
    650: ("array-final-element",
          "Write are_Equal(arr1, arr2, n, m) to compare two lists of integers of lengths "
          "n and m as multisets. Ignore order, keep multiplicities and leave both lists "
          "intact. [1, 3] and [3, 1] match, but [1, 3] and [1, 4] differ.",
          """from collections import Counter

def are_Equal(arr1, arr2, n, m):
    return n == m and Counter(arr1) == Counter(arr2)"""),
    677: ("zero-angle",
          "Write validity_triangle(a, b, c) returning a Boolean. Can these three integer "
          "angles in degrees form a nondegenerate Euclidean triangle? Try (45, 75, 60) "
          "and (0, 90, 90).",
          """def validity_triangle(a, b, c):
    return min(a, b, c) > 0 and a + b + c == 180"""),
    826: ("triangle-degenerate-and-order",
          "Implement check_Type_Of_Triangle(a, b, c) for integer side lengths in any order. "
          "Return 'Invalid' for nonpositive sides or a failed strict triangle inequality, including "
          "(1, 0, 1) and (1, 2, 3). Otherwise return 'Acute-angled Triangle', "
          "'Right-angled Triangle' or 'Obtuse-angled Triangle'. Try (5, 4, 3).",
          """def check_Type_Of_Triangle(a, b, c):
    x, y, z = sorted((a, b, c))
    if x <= 0 or x + y <= z:
        return "Invalid"
    difference = x*x + y*y - z*z
    if difference == 0:
        return "Right-angled Triangle"
    if difference < 0:
        return "Obtuse-angled Triangle"
    return "Acute-angled Triangle" """.rstrip()),
    850: ("negative-angle",
          "Write is_triangleexists(a, b, c) to test whether integer angles in degrees admit "
          "a Euclidean triangle of positive area. Return True for (90, 45, 45) and False "
          "for (-10, 80, 110). Explain why checking the angle sum alone is insufficient.",
          """def is_triangleexists(a, b, c):
    # A negative or zero angle can still be part of a sum of 180.
    return all(angle > 0 for angle in (a, b, c)) and a + b + c == 180"""),
    866: ("august-spelling",
          "Write check_monthnumb(monthname2) for English month names in title case. "
          "Return True exactly for months with 31 days, including August. Return False "
          "for unrecognized names.",
          """def check_monthnumb(monthname2):
    return monthname2 in {
        'January', 'March', 'May', 'July', 'August', 'October', 'December'
    }"""),
    891: ("decimal-digit-count",
          "Implement same_Length(A, B) for integers. Compare their decimal digit counts, "
          "ignoring signs and counting zero as one digit. Avoid floating-point conversion. "
          "For example, (-12, 34) should give True and (9, 10) should give False.",
          """def same_Length(A, B):
    a, b = abs(A), abs(B)
    while a >= 10 and b >= 10:
        a //= 10
        b //= 10
    return a < 10 and b < 10"""),
    914: ("short-alternation",
          "Write is_Two_Alter(s) to recognize strings made of exactly two distinct "
          "alternating characters. Return True for 'ab' and 'aba', False for '', 'a' and 'aa'.",
          """def is_Two_Alter(s):
    return len(s) >= 2 and s[0] != s[1] and s[2:] == s[:-2]"""),
    967: ("vowels-case-duplicates",
          "Write check(string) to return 'accepted' if all five vowels a, e, i, o, u occur, "
          "ignoring case, and 'not accepted' otherwise. Test 'SEEquoiaL' and 'AaEeI'.",
          """def check(string):
    if set('aeiou').issubset(string.lower()):
        return 'accepted'
    return 'not accepted'"""),
}


def repair(r):
    if (r.get("topic"), r.get("language"), r.get("split"), r.get("source")) != (
            "python", "en", "train", _SOURCE):
        return None
    key = r.get("source_id")
    if key not in _PINS or sha256((r["prompt"] + "\n" + r["response"]).encode()).hexdigest() != _PINS[key]:
        return None
    reason, question, code = _FIXES[int(key.removeprefix("mbpp-train-"))]
    return "In Python 3, " + question[0].lower() + question[1:], f"```python\n{code}\n```", reason


def rows():
    """Left-to-right consumption at the final incomplete pair, including equal-length controls."""
    for n in range(5):
        for extra in range(4):
            if n == extra == 0:
                continue
            a = list(range(10, 10+n+extra))
            b = list(range(-n, 0))
            for variant, expression in (("first", "zip(a, b)"), ("second", "zip(b, a)"),
                                        ("longest", "zip_longest(a, b)")):
                longest = variant == "longest"
                code = ("from itertools import zip_longest\n" if longest else "") + (
                    f"a = iter({a})\nb = iter({b})\npairs = list({expression})\n"
                    "print(len(pairs), list(a))")
                if longest:
                    why = ("zip_longest consumes both iterators and fills missing positions with None.",
                           "zip_longest вичерпує обидва ітератори й підставляє None замість відсутніх значень.")
                elif extra == 0:
                    why = ("Both inputs have equal length. All items are paired.",
                           "Обидві послідовності мають однакову довжину. Усі елементи утворили пари.")
                elif variant == "first":
                    why = (f"zip reads {a[n]} from a before it finds b exhausted. That value is "
                           "consumed without forming a pair.",
                           f"zip бере з a значення {a[n]}, а потім виявляє, що b вичерпано. "
                           "Це значення вже зчитано, хоча пара не утворилася.")
                else:
                    why = (f"zip checks b first. When b runs out, {a[n]} is still waiting in a.",
                           f"zip спочатку звертається до b. Коли b вичерпано, значення {a[n]} ще доступне в a.")
                length = len(a) if longest else n
                rest = [] if longest else a[n + (variant == "first"):]
                for lang, question, reason in zip(("en", "uk"), (
                    "What does this Python 3 program print? Explain how much of iterator a was consumed.",
                    "Що виведе програма мовою Python 3? Поясни, яку частину ітератора a вже зчитано."),
                    why, strict=True):
                    yield dict(topic="python", family="zip-consumption", group=f"zip-consumption-{n}-{extra}",
                               variant=variant, lang=lang, prompt=f"{question}\n\n```python\n{code}\n```",
                               response=f"`{length} {rest}` {reason}")
