"""Check the 14 non-FLD logic templates in worked-v2 from their displayed facts.

The checks concern these fixed templates and their certificates, not arbitrary prose.
Truth tables use bit i for the assignment whose ABC binary representation is i.
"""
import re
from functools import reduce
from operator import and_


def require(ok):
    if not ok:
        raise ValueError("invalid worked logic problem, certificate or result")


def fields(pattern, text):
    match = re.fullmatch(pattern, text)
    require(match)
    return match.groups()


def truth(expr):
    """Parse the bank's parenthesized Boolean grammar, never execute the prompt."""
    tokens = iter(re.findall(r"->|\S", expr))
    def token():
        return next(tokens, None)

    def read(t):
        if t == "~":
            return 255 ^ read(token())
        if t == "(":
            left = read(token())
            op = token()
            while op != ")":
                require(op in ("&", "|", "->"))
                right = read(token())
                left = {"&": left & right, "|": left | right, "->": (~left | right) & 255}[op]
                op = token()
            return left
        require(t in ("A", "B", "C"))
        return {"A": 240, "B": 204, "C": 170}[t]

    result = read(token())
    require(token() is None)
    return result


def syllogism(query, proof):
    premises, goal = fields(r"A,B,C != empty; (.+); \|= (.+) \? \{0,1\}", query)

    def holds(model, rule):
        op, x, y = fields(r"(all|none|some|some_not)\(([ABC]),([ABC])\)", rule)
        a, b = model[x], model[y]
        return {"all": a <= b, "none": not a & b, "some": bool(a & b), "some_not": bool(a - b)}[op]

    def valid(m):
        return all(m.values()) and all(holds(m, rule) for rule in premises.split("; "))

    # Multiplicities and objects outside all three sets cannot affect these predicates.
    def members(mask):
        return {i for i in range(1, 8) if mask >> i & 1}

    models = [{s: members(mask & truth(s)) for s in "ABC"} for mask in range(0, 256, 2)]
    eligible = [m for m in models if valid(m)]
    if all(holds(m, goal) for m in eligible):
        require(re.findall(r"\d+", proof) == [str(len(eligible))])
        return 1
    sets = fields(r".+: A=\{([\d,]+)\}; B=\{([\d,]+)\}; C=\{([\d,]+)\}\..+", proof)
    witness = {s: set(map(int, nums.split(","))) for s, nums in zip("ABC", sets)}
    require(valid(witness) and not holds(witness, goal))
    return 0


def symbolic(family, q, proof):
    if family == "mt-L1":
        expr, = fields(r"A,B,C in \{0,1\}\^3; #\((.+)=1\)=\?", q)
        mask = truth(expr)
        expected = [f"{i:03b}" for i in range(8) if mask >> i & 1]
        valid = [", ".join(expected)] if expected else ["none", "жодного"]
        require("8" in proof and proof.split(": ")[-1].removesuffix(".") in valid)
        return len(expected)
    if family == "mt-L2":
        x, y = map(truth, fields(r"(.+) <=> (.+); equivalent=\? \{0,1\}", q))
        if x != y:
            bits, l, r = fields(r".+\(A,B,C\)=([01]{3}): ([01]) != ([01])\.", proof)
            i = int(bits, 2)
            require(l != r and int(l) == (x >> i & 1) and int(r) == (y >> i & 1))
        else:
            require("8" in proof and "!=" not in proof)
        return int(x == y)
    if family == "mt-L3":
        return syllogism(q, proof)
    if family == "mt-L5":
        a, d, k = map(int, fields(r"S\(n\)=n\*\(2\*(\d+)\+\(n-1\)\*(\d+)\)/2; k=(\d+); S\(k\+1\)-S\(k\)=\?", q))
        require(proof == f"S(k+1) - S(k) = {a} + {k} * {d} = {a + k*d}")
        return a + k*d
    if family == "mt-L4":
        clauses, goal = fields(r"(.+); \|= (.+) \? \{0,1\}", q)
        mask = ~truth(goal)
    else:
        require(family == "mt-L6")
        clauses, = fields(r"SAT\{(.+)\}=\? \{0,1\}", q)
        mask = 255
    solutions = reduce(and_, map(truth, clauses.split("; ")), mask)
    if solutions:
        bits, = fields(r".+\(A,B,C\)=([01]{3})[.:].+", proof)
        require(solutions >> int(bits, 2) & 1)
    else:
        require("8" in proof and "(A,B,C)=" not in proof)
    return int(not solutions) if family == "mt-L4" else int(bool(solutions))


def skills(family, q, a, en):
    nums = [int(v) for v in re.findall("[0-9]+", q)]
    atoms = re.findall("[A-Z][0-9]{3}", q)
    if family == "skills-logic-00":
        x, d, start, step = nums
        require(x == start and d == step)
        base, step_word = ("Base", "Step") if en else ("База", "Крок")
        return f"{base} n = 0: {x} + {d}·0 = {x}. {step_word}: aₙ₊₁ = aₙ + {d} = {x} + {d}n + {d} = {x} + {d}(n + 1)."
    if family == "skills-logic-01":
        start, x, one, d = nums
        require(start == 0 and one == 1 and x == d + 1 and d > 0)
        assume, then = ("Assume", "Then") if en else ("Нехай", "Тоді")
        return (f"n = 0: {x}⁰ − 1 = 0. {assume} {x}ⁿ − 1 = {d}k, k ∈ ℤ. "
                f"{then} {x}ⁿ⁺¹ − 1 = {x}({x}ⁿ − 1) + {d} = {d}({x}k + 1).")
    if family == "skills-logic-02":
        lines = {}
        require(len(q.splitlines()) == 5 and len(a.splitlines()) == 2)
        for i, line in enumerate(q.splitlines()[1:], 1):
            lines[i], = fields(fr"{i}\. (.+)", line)
        for i, line in enumerate(a.splitlines(), len(lines)+1):
            x, j, k = fields(fr"{i}\. ([A-Z]\d+) \((\d+), (\d+)\)\.", line)
            require(int(j) in lines and lines.get(int(k)) == f"{lines[int(j)]} → {x}")
            lines[i] = x
        require(atoms and lines[6] == atoms[0])
        return a
    if family == "skills-logic-03":
        t, x, y, nx, z, ny, w = atoms
        require((nx, ny, z, w) == (x, y, t, t) and len({x, y, t}) == 3)
        require(q.endswith(f"(1) {x} ∨ {y}. (2) ¬{x} ∨ {t}. (3) ¬{y} ∨ {t}."))
        return f"(4) {y} ∨ {t} [1, 2]. (5) {t} [4, 3]."
    if family == "skills-logic-04":
        x, y, fact, goal = atoms if en else atoms[1:] + atoms[:1]
        require(x != y and f"{x} → {y}" in q)
        if (fact, goal) == (x, y):
            return ("Yes. " if en else "Так. ") + f"{x} → {y}, {x} ⊢ {y} (modus ponens)."
        require((fact, goal) == (y, x))
        return (("No. " if en else "Ні. ") + f"{x} = 0, {y} = 1. " +
                ("Both premises are true and the conclusion is false." if en else "Обидва засновки істинні, а висновок хибний."))
    if family == "skills-logic-05":
        x, y, y2, z, nz, nx = atoms
        require((y2, nz, nx) == (y, z, x) and f"{x} → {y}, {y} → {z}" in q and f"¬{z}" in q and f"¬{x}" in q)
        return f"1. {y} → {z}, ¬{z} ⊢ ¬{y}.\n2. {x} → {y}, ¬{y} ⊢ ¬{x}."
    if family == "skills-logic-06":
        x, _, y, _, z, w, _, _ = atoms
        require(len({x, y, z, w}) == 4 and f"{x} → {y}, {y} ∧ {z} → {w}, {w} → {z}." in q)
        return f"{x}, {y}. " + (f"The second rule still needs {z}, and deriving {z} would require {w}." if en
                                else f"Для другого правила бракує {z}, а для виведення {z} потрібен {w}.")
    require(family == "skills-logic-07")
    x, b, d = nums if en else nums[1:]
    require(x == d and d > 0)
    if b % d:
        return ("False. " if en else "Хибне. ") + f"n = 1: {x+b} mod {d} = {b%d} ≠ 0."
    return ("True. " if en else "Істинне. ") + f"{x}n + {b} = {d}(n + {b//d})."


def verify(row):
    for key in ("family", "prompt", "answer", "lang"):
        require(isinstance(row.get(key), str))
    family, q, a = row["family"], row["prompt"], row["answer"]
    require(row["lang"] in {"uk", "en"})
    en = row["lang"] == "en"
    if family.startswith("mt-L"):
        prompt, suffix = q.splitlines()
        proof, result = a.splitlines()
        marker = "Answer: " if en else "Відповідь: "
        require(suffix == marker + "?" and result == marker + str(symbolic(family, prompt, proof)))
    else:
        require(a == skills(family, q, a, en))
