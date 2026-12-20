"""Read the rendered tasks back and compare two independent exact solutions."""
from collections import Counter
from fractions import Fraction
import gzip
import importlib.util
import io
from itertools import product
import json
from pathlib import Path
import re
import unittest
import unicodedata

import statements

ARCHIVE = Path(__file__).resolve().parents[1] / "all-topics-20261215"
spec = importlib.util.spec_from_file_location("original_reason", ARCHIVE / "test_reason.py")
legacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)


def archived_rows():
    # These source prompts and responses were unchanged in the intervening releases.
    files = sorted((ARCHIVE / "release").glob("train.jsonl.gz.part*"))
    with gzip.open(io.BytesIO(b"".join(p.read_bytes() for p in files))) as data:
        for line in data:
            if b"reason-20261130-" in line:
                yield json.loads(line)


def tag_probability(n, lines):
    """Assign each tag a subset of the n objects, including the empty set."""
    tags = sorted(set(re.findall("“([^”]+)”", " ".join(lines))))
    predicates = []
    for line in lines:
        x, y = [tags.index(t) for t in re.findall("“([^”]+)”", line)]
        form = re.sub("“[^”]+”", "_", line)
        test = {"Every object tagged _ is also tagged _": lambda a, b: a & ~b == 0,
                "No object has both tags _ and _": lambda a, b: a & b == 0,
                "At least one object has both tags _ and _": lambda a, b: a & b != 0}[form]
        predicates.append((test, x, y))
    good = total = 0
    check, a, b = predicates.pop()
    for sets in product(range(1 << n), repeat=len(tags)):
        if all(f(sets[i], sets[j]) for f, i, j in predicates):
            total += 1
            good += check(sets[a], sets[b])
    return Fraction(good, total)


def literal(t):
    t = t.lower()
    negative = " not " in t or " не " in t
    atom = re.sub(r" does not (\w+)$", r" \1s", t).replace(" not ", " ").replace(" не ", " ")
    atom = {"стрілка приладу піднята": "стрілка висока",
            "кришка щільно прилягає": "кришка щільна",
            "кришка прилягає щільно": "кришка щільна"}.get(atom, atom)
    if not legacy.ATOMS.fullmatch(atom):
        raise ValueError(t)
    return atom, not negative


def boolean_probability(original, lines):
    before = [s for s in original.split(". ")[1:] if legacy.ATOMS.search(s)]
    clauses = []
    names = set()
    for prev, text in zip(before, lines, strict=True):
        m = re.fullmatch(r"(?:If (.+), then (.+)|Якщо (.+), то (.+))", text)
        either = re.fullmatch(r"(?:Either (.+) or (.+), or both|"
                              r"Істинне щонайменше одне з двох тверджень «(.+)» і «(.+)»)", text)
        terms = [literal(t) for t in (m or either).groups() if t] if m or either else [literal(text)]
        # Check every sign and relation, even when a redundant premise masks a change in probability.
        expected = []
        for atom in legacy.ATOMS.finditer(prev):
            neg = prev[:atom.start()].endswith(("false that ", "not the case that ", "хибно, що ", "не є так, що "))
            neg |= prev[atom.end():].startswith((" is false", " does not hold", " не виконується"))
            expected.append((atom[0], not neg))
        implication = re.search(r"only if|implies|then |it follows that|should |випливає|, то |, тоді ", prev)
        if expected != terms or bool(m) != bool(implication):
            raise ValueError((prev, text))
        names.update(k for k, _ in terms)
        clauses.append((bool(m), terms))
    (target, sign), = clauses.pop()[1]
    good = total = 0
    for bits in product((False, True), repeat=len(names)):
        world = dict(zip(names, bits))
        for implies, terms in clauses:
            values = [world[k] == v for k, v in terms]
            if not ((not values[0] or values[1]) if implies else any(values)):
                break
        else:
            total += 1
            good += world[target] == sign
    return Fraction(good, total)


class StatementTests(unittest.TestCase):
    def test_archive(self):
        counts, seen = Counter(), set()
        for r in archived_rows():
            result = statements.repair(r)
            if result is None:
                continue
            p, answer, why = result
            self.assertEqual(answer, r["response"])
            self.assertIsNone(statements.repair(dict(r, prompt=p)))
            counts[why, r["language"]] += 1
            key = " ".join(unicodedata.normalize("NFKC", p).casefold().split())
            self.assertNotIn(key, seen)
            seen.add(key)
            intro, *premises, mark, claim, instruction = p.splitlines()
            uk = r["language"] == "uk"
            self.assertEqual(mark, "Перевір таке твердження." if uk else "Evaluate the following claim.")
            self.assertTrue(all(t.startswith("- ") and t.endswith(".") for t in premises))
            lines = [s[2:-1] for s in premises] + [claim[:-1]]
            old = r["prompt"].lower()
            if "distinct objects" in intro:
                n = int(re.search(r"exactly (\d+) distinct objects", intro)[1])
                self.assertEqual(legacy.CATS.findall(old), re.findall("“([^”]+)”", p))
                before, after = legacy.tags(old), tag_probability(n, lines)
            else:
                before, after = legacy.prop(old), boolean_probability(old, lines)
            self.assertEqual(before, after, r["source_id"])
            if r["topic"] == "probability":
                self.assertIn("рівноймовірними" if uk else "uniformly", instruction)
                self.assertEqual(answer, f"{after.numerator}/{after.denominator}")
            else:
                labels = ("спростовано", "доведено", "невідомо") if uk else ("disproved", "proved", "unknown")
                self.assertEqual(answer, labels[0 if not after else 1 if after == 1 else 2])
                self.assertIn(answer, instruction)
        self.assertEqual(counts, {("tag-quantifiers", "en"): 973,
                                  ("boolean-clauses", "en"): 768, ("boolean-clauses", "uk"): 333})

    def test_scope(self):
        row = next(r for r in archived_rows() if statements.repair(r))
        for change in (dict(topic="values"), dict(topic="politics"), dict(split="check"),
                       dict(source_id="unrelated"), dict(source="unrelated")):
            self.assertIsNone(statements.repair(dict(row, **change)))


if __name__ == "__main__":
    unittest.main()
