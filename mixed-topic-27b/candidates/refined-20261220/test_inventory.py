"""Verify each displayed example, verdict and proof against the inventory alone."""
from collections import Counter, defaultdict
import re
import unittest

import inventory
from test_statements import archived_rows

EN = "wood glass steel new clean marked counted fragile sharp dangerous wet cold light heavy strong".split()
UK = ("дерев'яний скляний сталевий новий чистий позначений порахований крихкий гострий "
      "небезпечний мокрий холодний легкий важкий міцний").split()
TAGS = dict(zip(EN+UK, EN+EN))
TAG = "|".join(TAGS)
ITEM = re.compile(r"\b(\w+ \d+)(?: is | was listed as |: | — | be )(?:made of )?("+TAG+r")\b")


def facts(text):
    return [(name, TAGS[prop]) for name, prop in ITEM.findall(text)]


class TestInventory(unittest.TestCase):
    def verify(self, text, response):
        intro, *lines, stock, example, question = text.splitlines()
        rules = {}
        for i, line in enumerate(lines, 1):
            self.assertRegex(line, rf"^(?:Rule|Правило) {i}[.:] ")
            props = [TAGS[x] for x in re.findall(r"\b("+TAG+r")\b", line)]
            if re.search("cannot|Nothing|No object|Жоден|не може", line):
                rules[str(i)] = set(props), None
            else:
                rules[str(i)] = set(props[:-1]), props[-1]
        initial = defaultdict(set)
        for name, tag in facts(stock):
            initial[name].add(tag)
        (a, x), (b, y) = facts(example)
        number = re.search(r"(?:rule|Правило|правилом) (\d+)", example)[1]
        self.assertEqual(a, b)
        self.assertIn(x, initial[a])
        self.assertEqual(rules[number], ({x}, y))
        (obj, goal), = facts(question)
        self.assertIn(obj, initial)

        # The least closed set is a countermodel for every non-entailed tag.
        closed = {k: v.copy() for k, v in initial.items()}
        for tags in closed.values():
            for _ in rules:
                for required, result in rules.values():
                    if result and required <= tags:
                        tags.add(result)
            for required, result in rules.values():
                if result is None:
                    self.assertFalse(required <= tags)
        yes, *proof = response.split()
        self.assertEqual(yes in ("yes", "так"), goal in closed[obj])
        requested = "proof order" in question or "у порядку доведення" in question
        self.assertEqual(bool(proof), requested and goal in closed[obj])
        if proof:
            known = initial[obj].copy()
            for number in proof:
                required, result = rules[number]
                self.assertTrue(required <= known)
                self.assertTrue(result and result not in known)
                known.add(result)
            self.assertEqual(result, goal)
        return requested, yes, any({"light", "heavy"} <= v for v in closed.values())

    def test_archive(self):
        counts, seen = Counter(), set()
        opposite = listed = 0
        for row in archived_rows():
            result = inventory.repair(row)
            if not result:
                continue
            prompt, answer, kind = result
            self.assertEqual((answer, kind), (row["response"], "inventory-tags"))
            self.assertIsNone(inventory.repair(dict(row, prompt=prompt)))
            self.assertNotIn("was listed as", prompt)
            self.assertEqual(facts(row["prompt"]), facts(prompt))
            before = row["prompt"].replace(" was listed as ", " is ").split(". ", 1)[1]
            self.assertTrue(before.startswith(" ".join(prompt.splitlines()[1:-1])+" "))
            key = " ".join(prompt.casefold().split())
            self.assertNotIn(key, seen)
            seen.add(key)
            requested, label, conflict = self.verify(prompt, answer)
            counts[requested, label] += 1
            opposite += conflict
            listed += "was listed as" in row["prompt"]
        self.assertEqual((opposite, listed), (498, 964))
        self.assertEqual(counts, {(True, "yes"): 906, (True, "no"): 328,
                                  (True, "так"): 424, (True, "ні"): 145,
                                  (False, "yes"): 520, (False, "no"): 192,
                                  (False, "так"): 229, (False, "ні"): 83})

    def test_scope_and_corruption(self):
        row = next(r for r in archived_rows() if inventory.repair(r) and r["response"] == "yes 1")
        for change in (dict(topic="values"), dict(topic="politics"), dict(split="check"),
                       dict(source_id="unrelated"), dict(source="unrelated")):
            self.assertIsNone(inventory.repair(dict(row, **change)))
        prompt, *_ = inventory.repair(row)
        for bad in ("no", "yes", "yes 1 1"):
            with self.assertRaises(AssertionError):
                self.verify(prompt, bad)


if __name__ == "__main__":
    unittest.main()
