"""Solve the printed reading logs as sets of stories, without the bit masks."""
from collections import Counter, defaultdict
from itertools import permutations, product
import re
import unittest

import quantifiers


def solve(table, k, claim):
    true, false = [], []
    for values in product((0, 1), repeat=5):
        if sum(values) != k:
            continue
        chosen = "".join(c for c, v in zip("abcde", values) if v)
        read = [{j for j, cell in enumerate(line) if cell == "1" or cell in chosen}
                for line in table]
        holds = {"each": all(read), "empty": set() in read,
                 "common": bool(set.intersection(*read)),
                 "missing": not set.intersection(*read)}[claim]
        (true if holds else false).append(chosen)
    verdict = "__PROVED__" if not false else "__DISPROVED__" if not true else "__UNKNOWN__"
    return sorted(true), sorted(false), verdict


def shape(table):
    # Rename the letters freely, permute columns, and sort the readers.
    return min(tuple(sorted("".join(line[j] if line[j].isdigit() else "?" for j in order)
                            for line in table)) for order in permutations(range(5)))


class TestQuantifiers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(quantifiers.rows())

    def check_answer(self, row):
        intro, header, *data, task = row["prompt"].splitlines()
        uk = row["lang"] == "uk"
        k = int(re.search(r"рівно ([23])" if uk else r"exactly ([23])", intro)[1])
        self.assertEqual(header.split(), list("12345"))
        self.assertEqual([line.split()[0] for line in data], list("ABCD"))
        table = tuple("".join(line.split()[1:]) for line in data)
        self.assertEqual([len(r) for r in table], [5]*4)
        self.assertEqual(Counter("".join(table)), Counter("0"*8 + "1"*7 + "abcde"))
        sentence = task.split(": ", 1)[1].split(".")[0]
        claims = (("Кожен читач", "Хоча б один читач", "Є оповідання", "Немає оповідання")
                  if uk else ("Every reader", "At least one reader", "There is a story", "No story"))
        claim, = (name for start, name in zip(claims, ("each", "empty", "common", "missing"))
                  if sentence.startswith(start))
        version = int(row["variant"].split("-")[1])
        self.assertEqual(row["variant"], f"table-{version}-{claim}")
        yes, no, verdict = solve(table, k, claim)
        pos, neg, none = ("Істинне", "Хибне", "немає") if uk else ("True", "False", "none")
        expected = (f"C(5,{k}) = 10. {pos} ({len(yes)}): {', '.join(yes) or none}. "
                    f"{neg} ({len(no)}): {', '.join(no) or none}. {verdict}")
        self.assertEqual(row["response"].split(". ", 1)[1], expected)
        return version, claim, k, table, verdict

    def test_certificates(self):
        self.assertEqual(len(self.rows), 1536)
        self.assertEqual(len({" ".join(r["prompt"].casefold().split()) for r in self.rows}), 1536)
        counts = Counter()
        for row in self.rows:
            _, claim, k, _, verdict = self.check_answer(row)
            counts[row["lang"], k, verdict] += 1
        self.assertEqual(len(counts), 2*2*3)
        self.assertEqual(set(counts.values()), {128})

    def test_swaps_translations_and_groups(self):
        groups = defaultdict(dict)
        for row in self.rows:
            version, claim, k, table, verdict = self.check_answer(row)
            groups[row["group"]][version, claim, row["lang"]] = k, table, verdict
        self.assertEqual(len(groups), 96)
        seen = set()
        signatures = Counter()
        for group in groups.values():
            self.assertEqual(len(group), 16)
            for (v, claim, lang), record in group.items():
                self.assertEqual(record, group[v, claim, "en"])
                self.assertEqual(record[:2], group[v, "each", lang][:2])
                self.assertNotEqual(record[2], group[1-v, claim, lang][2])
            k, first, _ = group[0, "each", "en"]
            m, second, _ = group[1, "each", "en"]
            self.assertEqual(k, m)
            diff = [(a, b) for a, b in zip("".join(first), "".join(second)) if a != b]
            self.assertCountEqual(diff, [("0", "1"), ("1", "0")])
            seen.update((shape(first), shape(second)))
            for v in range(2):
                signatures[k, group[v, "each", "en"][2], group[v, "common", "en"][2]] += 1
        self.assertEqual(len(signatures), 12)
        self.assertEqual(set(signatures.values()), {16})
        self.assertEqual(len(seen), 192)

    def test_corrupted_certificate(self):
        row = self.rows[0]
        broken = re.sub(r": [a-e]{2,3}\b", ": zz", row["response"], count=1)
        with self.assertRaises(AssertionError):
            self.check_answer(dict(row, response=broken))
        with self.assertRaises(AssertionError):
            self.check_answer(dict(row, response=row["response"].rsplit(" ", 1)[0]))
