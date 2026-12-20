"""Read the rendered questions back. No hidden slot assignment or probability factors."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import permutations
import gzip
import json
import re
import unittest

import assemble as a
import boxes
from test_lots import enumerate_box



def read(stem):
    return list(map(json.loads, gzip.decompress((a.HERE/(stem+".jsonl.gz")).read_bytes()).splitlines()))


class TestPass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = read("train_candidate")
        cls.old, cls.dev = a.inputs()
        cls.boxes = [r for r in cls.train if r["family"] == boxes.FAMILY]

    def test_disjointness_and_dose(self):
        self.assertEqual(boxes.overlap(self.old, self.dev)["same_update"], 336)
        self.assertEqual(boxes.overlap(self.train, self.dev),
                         dict(held=480, same_update=0, same_value=0, same_or_swapped_value=0,
                              shift={"up": 972, "down": 972, "same": 216}))
        self.assertEqual(len(self.boxes), 4320)
        self.assertEqual(Counter(Counter(r["group_id"] for r in self.boxes).values()), {32: 135})
        self.assertEqual(Counter(r["language"] for r in self.train), {"en": 4088, "uk": 4088})
        with self.assertRaises(FileExistsError):
            a.run(a.HERE)

    def test_bead_counts(self):
        for row in self.boxes:
            prompt = row["problem"]
            n, red_a, red_b, p, ten, q, other = map(int, re.findall(r"\d+", prompt))
            self.assertEqual((ten, other, p+q), (10, 10, 10))
            colors = re.findall(r"\b(red|blue|червона|синя)\b", ". ".join(prompt.split(". ")[-2:]))
            first, second = ("red" if word in ("red", "червона") else "blue" for word in colors)
            back = "Return" in prompt or "повертають" in prompt
            self.assertNotEqual(back, "aside" in prompt or "відкладають" in prompt)
            ha, sa, fa = enumerate_box(n, red_a, first, second, back)
            hb, sb, fb = enumerate_box(n, red_b, first, second, back)
            hits = p*ha + q*hb
            probability = Q(hits, p*sa+q*sb)
            post = "box A was chosen" in prompt or "обрали коробку A" in prompt
            self.assertEqual(post, row["query"] == "posterior")
            target = Q(p*ha, hits) if post else probability
            self.assertEqual(row["answer_exact"], str(target))
            self.assertTrue(row["answer"].endswith(f"= {target}."))
            shown = [*fa, *fb, Q(p, 10), fa[-1], Q(q, 10), fb[-1], probability]
            if post:
                shown += [Q(p, 10), fa[-1], probability, target]
            self.assertEqual(list(map(Q, re.findall(r"\d+/\d+", row["answer"]))), shown)

    def check_order(self, row):
        text, answer = row["problem"], row["answer"]
        jobs = re.search(r"\b[A-G]{5,7}\b", text)[0]
        rules = {j: set(map(int, d.split(","))) for j, d in re.findall(r"([A-G])=([\d,]+)", text)}
        fixed, slot = re.search(r"([A-G]) (?:must occupy slot|має посісти позицію) (\d)", text).groups()
        x, y = re.search(r"([A-G]) (?:before|перед) ([A-G])", text).groups()
        self.assertNotIn(fixed, rules)
        rules[fixed] = {int(slot)}
        self.assertEqual(set(rules), set(jobs))
        valid = ["".join(o) for o in permutations(jobs)
                 if all(i in rules[j] for i, j in enumerate(o, 1))]
        good = sum(o.index(x) < o.index(y) for o in valid)
        exact = Q(good, len(valid)) if valid else None
        self.assertEqual(row["answer_exact"], dict(total=len(valid), favorable=good,
                                                    probability=str(exact) if valid else None))
        if valid:
            self.assertEqual(answer.split(": ")[1].split(".")[0].split(", "), valid)
            self.assertIn(f"P({x}<{y}) = {good}/{len(valid)} = {exact}.", answer)
            k = 1 if exact == 1 else 0 if not exact else 2
            self.assertTrue(answer.endswith((("never.", "always.", "sometimes.")[k],
                                              ("ніколи.", "завжди.", "інколи.")[k])))
        else:
            subset = re.search(r"\b[A-G]{2,}\b", answer)[0]
            slots = set(map(int, re.search(r"\{([0-9,]+)\}", answer)[1].split(",")))
            self.assertEqual(set.union(*(rules[j] for j in subset)), slots)
            self.assertLess(len(slots), len(set(subset)))
            self.assertTrue(answer.endswith(("undefined.", "не визначена.")))
        return (len(valid), good), (fixed, slot, x, y, rules)

    def test_pinned_slots(self):
        groups = defaultdict(dict)
        for r in self.train + read("orders_public_dev"):
            if r["family"] == "slot-orders":
                result, parsed = self.check_order(r)
                groups[r["group_id"]][parsed[1], r["language"]] = result, parsed
                self.assertEqual(r["split"] == a.DEV, len(parsed[-1]) == 7)
        self.assertEqual(len(groups), 120)
        for panel in groups.values():
            self.assertEqual(len(panel), 8)
            verdicts, tables = set(), set()
            for (slot, lang), ((n, m), spec) in panel.items():
                self.assertEqual(panel[slot, lang], panel[slot, "uk"])
                fixed, _, x, y, rules = spec
                tables.add((x, y, fixed, tuple((j, tuple(sorted(d))) for j, d in rules.items() if j != fixed)))
                verdicts.add("bad" if not n else "never" if not m else "all" if n == m else "some")
            self.assertEqual(verdicts, {"bad", "never", "all", "some"})
            self.assertEqual(len(tables), 1)

    def test_reject_false_impossibility(self):
        row = read("orders_public_dev")[0]
        with self.assertRaises(AssertionError):
            self.check_order(dict(row, answer_exact={}))
