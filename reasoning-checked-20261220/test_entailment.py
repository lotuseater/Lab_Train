"""Independent bit-parallel truth tables for the displayed bilingual entailment triplets."""
import re
import unittest
from collections import Counter, defaultdict
from functools import lru_cache

from entailment import rows

LABELS = {"__PROVED__", "__DISPROVED__", "__UNKNOWN__"}


@lru_cache(None)
def variables(n):
    # Bit i denotes the assignment formed from i's binary representation in A..O order.
    return {chr(65+j): int(("1" * (1 << (n-j-1)) + "0" * (1 << (n-j-1))) * (1 << j), 2)
            for j in range(n)}


def solve(premises, question):
    constraints = premises.rstrip(".").split(". ")
    n = len(constraints)
    table = variables(n)

    def matches(term):
        name, bit = term.split("=")
        return table[name] if bit == "1" else ~table[name]

    valid = (1 << (1 << n)) - 1
    for term in constraints:
        if " ⇒ " in term:
            premise, conclusion = term.split(" ⇒ ")
            valid &= ~matches(premise) | matches(conclusion)
        elif " ⊕ " in term:
            x, y = term.split(" ⊕ ")
            valid &= matches(y) ^ table[x]
        else:
            valid &= matches(term)
    q = matches(question.split(": ")[1].split(".")[0])
    return valid, q, n


class TestEntailment(unittest.TestCase):
    def test_truth_tables_and_certificates(self):
        for r in rows():
            _, premises, question = r["problem"].splitlines()
            valid, q, n = solve(premises, question)
            self.assertEqual(valid.bit_count(), 2)
            correct = "__PROVED__" if valid & q == valid else "__DISPROVED__" if not valid & q else "__UNKNOWN__"
            self.assertEqual(r["answer_exact"], {"verdict": correct})
            self.assertTrue(r["answer"].endswith(" " + correct))
            names, witnesses = re.search(r"([A-O]+) = ([01, ]+)\.", r["answer"]).groups()
            self.assertEqual(names, "ABCDEFGHIJKLMNO"[:n])
            assignments = witnesses.split(", ")
            self.assertTrue(all(len(bits) == n and (valid >> int(bits, 2)) & 1 for bits in assignments))
            self.assertEqual({(q >> int(bits, 2)) & 1 for bits in assignments},
                             {0, 1} if correct == "__UNKNOWN__" else {int(correct == "__PROVED__")})

    def test_matched_groups(self):
        data = list(rows())
        self.assertEqual(Counter(r["split"] for r in data), {"train_candidate": 576, "public_dev": 144})
        for key in ("id", "problem"):
            self.assertEqual(len({r[key] for r in data}), len(data))
        groups = defaultdict(list)
        for r in data:
            groups[r["group_id"]].append(r)
        for group in groups.values():
            self.assertEqual(len(group), 6)
            self.assertEqual(len({r["split"] for r in group}), 1)
            for lang in ("en", "uk"):
                triplet = [r for r in group if r["language"] == lang]
                self.assertEqual({r["answer_exact"]["verdict"] for r in triplet}, LABELS)
                self.assertEqual(len({r["problem"].splitlines()[-1] for r in triplet}), 1)
                self.assertEqual(len({tuple(sorted(r["problem"])) for r in triplet}), 1)
                clauses = [r["problem"].splitlines()[1].split(". ") for r in triplet]
                changes = [c for c in zip(*clauses) if len(set(c)) > 1]
                self.assertEqual(len(changes), 3)
                for change in changes:
                    self.assertEqual(len({c.split(" ⊕ ")[0] for c in change}), 1)
                    self.assertEqual(len({c[-1] for c in change}), 1)
