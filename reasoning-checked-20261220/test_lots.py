"""Independently count ordered pairs of physical beads from the rendered prompts."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
import re
import unittest

from lots import rows


def enumerate_box(n, red, first, second, replace):
    colors = ["red"] * red + ["blue"] * (n-red)
    pairs = [(colors[i], colors[j]) for i, j in product(range(n), repeat=2) if replace or i != j]
    match_first = sum(x == first for x, _ in pairs)
    hits = pairs.count((first, second))
    return hits, len(pairs), (Fraction(match_first, len(pairs)),
                             Fraction(hits, match_first), Fraction(hits, len(pairs)))


class TestLots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = list(rows())

    def check_record(self, r):
        prompt = r["problem"]
        n, a, b, p, ten, q, ten2 = map(int, re.findall(r"\d+", prompt))
        self.assertEqual((ten, ten2, p+q), (10, 10, 10))
        self.assertEqual(r["group_id"], f"lots-{n}-{a}-{b}-{p}")
        self.assertEqual(r["split"], "public_dev" if n == 8 else "train_candidate")
        uk = prompt.startswith("У кожній")
        self.assertEqual(r["language"], "uk" if uk else "en")
        tail = ". ".join(prompt.split(". ")[-2:])
        colors = {"червона": "red", "синя": "blue"} if uk else {"red": "red", "blue": "blue"}
        first, second = [colors[word] for word in re.findall(r"\b(" + "|".join(colors) + r")\b", tail)]
        replace = ("повертають" if uk else "Return") in prompt
        self.assertNotEqual(replace, ("відкладають" if uk else "aside") in prompt)
        self.assertEqual(r["variant"], f"{first}-{second}-" + ("return" if replace else "aside"))
        posterior = ("обрали коробку A" if uk else "box A was chosen") in prompt
        self.assertEqual(r["query"], "posterior" if posterior else "predictive")

        ha, size_a, factors_a = enumerate_box(n, a, first, second, replace)
        hb, size_b, factors_b = enumerate_box(n, b, first, second, replace)
        hits = p*ha + q*hb
        total = Fraction(hits, p*size_a + q*size_b)
        value = Fraction(p*ha, hits) if posterior else total
        self.assertEqual(r["answer_exact"], str(value))
        self.assertTrue(r["answer"].endswith(f"= {value}."))
        expected = [*factors_a, *factors_b, Fraction(p, 10), factors_a[2],
                    Fraction(q, 10), factors_b[2], total]
        if posterior:
            expected.extend([Fraction(p, 10), factors_a[2], total, value])
        self.assertEqual(list(map(Fraction, re.findall(r"\d+/\d+", r["answer"]))), expected)

    def test_rendered_arithmetic(self):
        for r in self.data:
            with self.subTest(id=r["id"]):
                self.check_record(r)

    def test_reject_corruptions(self):
        r = self.data[0]
        for change in ({"answer_exact": "0"}, {"problem": r["problem"].replace("aside", "Return")},
                       {"answer": re.sub(r"\d+/\d+", "0/1", r["answer"], count=1)}):
            with self.assertRaises(AssertionError):
                self.check_record({**r, **change})

    def test_pairs_and_splits(self):
        self.assertEqual(Counter(r["split"] for r in self.data), {"train_candidate": 4320, "public_dev": 960})
        groups = defaultdict(dict)
        shifts = defaultdict(Counter)
        for r in self.data:
            first, second, mode = r["variant"].split("-")
            key = (r["query"], r["language"], first == second, mode)
            value = Fraction(r["answer_exact"])
            group = groups[r["group_id"]]
            self.assertNotIn(key, group)
            group[key] = value
            if r["query"] == "posterior":
                prior = Fraction(int(r["group_id"].split("-")[-1]), 10)
                shifts[r["split"]][(value > prior) - (value < prior)] += 1
        self.assertEqual(shifts["train_candidate"], {-1: 972, 0: 216, 1: 972})
        self.assertEqual(shifts["public_dev"], {-1: 216, 0: 48, 1: 216})
        self.assertEqual(len(groups), 330)
        for group in groups.values():
            self.assertEqual(len(group), 16)
            for query, same in product(("predictive", "posterior"), (False, True)):
                aside, back = (group[query, "en", same, k] for k in ("aside", "return"))
                self.assertEqual((aside, back), (group[query, "uk", same, "aside"],
                                                  group[query, "uk", same, "return"]))
                if query == "posterior":
                    self.assertEqual(aside == back, not same)
                elif same:
                    self.assertLess(aside, back)
                else:
                    self.assertGreater(aside, back)


if __name__ == "__main__":
    unittest.main()
