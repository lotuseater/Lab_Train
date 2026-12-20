"""Recompute the targets from what the reader sees, without generator state."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
import re
import unittest

from applied import rows


class AppliedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = list(rows())
        cls.topics = defaultdict(list)
        for r in cls.records:
            cls.topics[r["topic"]].append(r)

    def test_complete_groups(self):
        sizes = {"analysis": 192, "machine-learning": 192, "planning": 240, "tool-use": 192,
                 "recall": 192, "english-evidence": 96}
        self.assertEqual({k: len(v) for k, v in self.topics.items()}, sizes)
        self.assertEqual(len({r["prompt"].casefold() for r in self.records}), sum(sizes.values()))
        by_group = defaultdict(Counter)
        for r in self.records:
            by_group[r["group"]][r["topic"], r["variant"], r["lang"]] += 1
        self.assertEqual(len(by_group), 120)
        for group in by_group.values():
            self.assertEqual(set(group.values()), {1})
            for topic, variant, lang in group:
                self.assertIn((topic, variant, "en"), group)
                self.assertEqual((topic, variant, "uk") in group, topic != "english-evidence")
            tally = Counter(t for t, _, _ in group)
            self.assertEqual("recall" in tally, "english-evidence" in tally)
            for t, n in tally.items():
                self.assertEqual(24 * n, sizes[t])

    def test_rates(self):
        verdicts = defaultdict(set)
        for r in self.topics["analysis"]:
            a, n, b, m = re.findall(r"\d+|\?", r["prompt"].split("\n", 1)[1])
            answer = r["response"]
            uk = r["lang"] == "uk"
            if "?" in (n, m):
                site = "A" if n == "?" else "B"
                self.assertIn(("цеху " if uk else "inspected at ") + site, answer)
                self.assertTrue(answer.startswith("Бракує даних." if uk else "Insufficient data."))
                op = "?"
            else:
                delta = int(a) * int(m) - int(b) * int(n)
                op = "<" if delta < 0 else ">" if delta > 0 else "="
                winner = {"<": "B", ">": "A", "=": "Однаково" if uk else "Tie"}[op]
                self.assertEqual(answer, f"{winner}. {a}/{n} {op} {b}/{m}.")
            verdicts[a, b, r["lang"]].add(op)
        self.assertEqual(len(verdicts), 48)
        self.assertTrue(all(s == set("<>=?") for s in verdicts.values()))

    def test_model_rankings(self):
        decisions = defaultdict(dict)
        for r in self.topics["machine-learning"]:
            question, table = r["prompt"].split("\n", 1)
            n, a, b, m, c, d = map(int, re.findall(r"\d+", table))
            pooled = "each example" in question or "кожен приклад" in question
            self.assertNotEqual(pooled, "each task" in question or "кожна з двох задач" in question)
            # Weight individual correct predictions, independently of the printed formulas.
            u, v = (1, 1) if pooled else (m, n)
            scores = []
            for x, y in ((a, c), (b, d)):
                self.assertTrue(0 <= x <= n and 0 <= y <= m)
                scores.append(Fraction(u*x + v*y, u*n + v*m))
            left, right = scores
            self.assertEqual(list(map(Fraction, re.findall(r" = ([\d/]+)\.", r["response"]))), scores)
            result = "A" if left > right else "B" if left < right else "tie"
            tie = "Однаково" if r["lang"] == "uk" else "Tie"
            self.assertTrue(r["response"].endswith(". " + (tie if result == "tie" else result) + "."))
            decisions[table, r["lang"]][pooled] = result
        self.assertEqual(len(decisions), 96)
        self.assertEqual(sum(set(d.values()) == {"A", "B"} for d in decisions.values()), 48)
        self.assertEqual(sum("tie" in d.values() for d in decisions.values()), 32)
        self.assertEqual(sum(d[True] == d[False] for d in decisions.values()), 16)

    def test_windows(self):
        outcomes = Counter()
        for r in self.topics["planning"]:
            a, b, c, d, duration = map(int, re.findall(r"\d+", re.sub(
                r"(\d\d):(\d\d)", lambda m: str(int(m[1])*60 + int(m[2])), r["prompt"])))
            available = set(range(a, b)) | set(range(c, d))
            starts = sorted(t for t in available if available.issuperset(range(t, t+duration)))
            printed = [60*int(h) + int(minute) for h, minute in re.findall(r"(\d\d):(\d\d)", r["response"])]
            if starts:
                self.assertEqual(printed, [starts[0], starts[0] + duration])
                outcomes[starts[0] < c] += 1
            else:
                self.assertFalse(printed)
                self.assertEqual(list(map(int, re.findall(r"\d+", r["response"]))), [max(b-a, d-c), duration])
                outcomes[None] += 1
        self.assertEqual(outcomes, {True: 96, False: 96, None: 48})

    def test_inventory_provenance(self):
        verdicts = defaultdict(Counter)
        for topic in ("recall", "english-evidence"):
            for r in self.topics[topic]:
                _, *lines, ask = r["prompt"].splitlines()
                key = re.search(r"K\d+", ask)[0]
                eligible = []
                for line in lines:
                    site, rev, count, state = line.split(" | ")
                    if key == site and state in ("підписано", "signed"):
                        eligible.append((int(rev), count))
                revision, value = max(eligible, default=(None, "?"))
                if topic == "recall":
                    self.assertEqual(r["response"], value)
                else:
                    proposed = re.search(r"has (\d+) maps", ask)[1]
                    status = "Unresolved" if not revision else "Supported" if proposed == value else "Contradicted"
                    self.assertTrue(r["response"].startswith(status + "."))
                    if revision:
                        self.assertIn(f"revision {revision} for {key} lists {value} maps.", r["response"])
                    verdicts[key][status] += 1
        for group in verdicts.values():
            self.assertEqual(set(group), {"Unresolved", "Supported", "Contradicted"})

    def test_argument_updates(self):
        updates = defaultdict(set)
        lengths = Counter()
        for r in self.topics["tool-use"]:
            first, patch = json.loads(r["prompt"].splitlines()[-1])
            state = first | patch
            missing = [key for key in ("room", "start", "minutes") if state[key] is None]
            self.assertEqual(json.loads(r["response"]), missing)
            updates[r["group"], r["lang"], tuple(sorted(patch.items()))].add(tuple(missing))
            lengths[len(missing)] += 1
        self.assertEqual(lengths, {0: 48, 1: 96, 2: 48})
        self.assertTrue(all(len(possible) == 2 for possible in updates.values()))


if __name__ == "__main__":
    unittest.main()
