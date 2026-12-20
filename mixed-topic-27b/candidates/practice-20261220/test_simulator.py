"""Reconstruct solutions from both rendered languages, without generator metadata."""
from collections import Counter, defaultdict
from fractions import Fraction as F
import json
import re
import unittest

import simulator


def numbers(text):
    return [F(x) for x in re.findall(r"-?\d+(?:/\d+)?", text)]


def examples(family):
    for row in simulator.rows():
        if row["family"] == family:
            yield row["prompt"], row["response"]


class TestGameLogs(unittest.TestCase):
    def test_pairs(self):
        groups = defaultdict(list)
        seen = set()
        for r in simulator.rows():
            self.assertNotIn(r["prompt"], seen)
            seen.add(r["prompt"])
            groups[r["group"]].append(r)
        self.assertEqual(len(seen), 1056)
        self.assertEqual(len(groups), 120)
        for group in groups.values():
            variants = defaultdict(dict)
            self.assertEqual(len({r["family"] for r in group}), 1)
            for r in group:
                variants[r["variant"]][r["lang"]] = r
            self.assertEqual(len(variants), 6 if group[0]["family"] == "time-grid" else 4)
            for pair in variants.values():
                self.assertEqual(set(pair), {"uk", "en"})
                for k in ("prompt", "response"):
                    self.assertEqual(numbers(pair["en"][k]), numbers(pair["uk"][k]))

    def test_structural_groups(self):
        owners = {}
        for row in simulator.rows():
            nums = numbers(row["prompt"])
            family = row["family"]
            if family == "height-model":
                # No calibration reading or query shared by two groups.
                x, _, y, _, query = nums
                self.assertNotIn(query, (x, y))
                keys = [("reading", x), ("reading", y), ("query", query)]
            elif family == "signed-step":
                u, v, _ = nums
                keys = [tuple(sorted((abs(u), abs(v))))]
            elif family == "time-grid":
                step, _, lo, hi = nums[:4]
                keys = [(step, hi-lo)]
            elif family == "park-axes":
                keys = [tuple(abs(b-a) for a,b in zip(nums, nums[3:]))]
            else:
                keys = [tuple(sorted(nums))]
            for key in keys:
                self.assertEqual(owners.setdefault((family, key), row["group"]), row["group"])

    def test_height(self):
        outcomes = Counter()
        for q, r in examples("height-model"):
            x, h, y, g, query = numbers(q)
            expected = []
            if h-x == g-y:
                expected += [h-x, query+h-x]
            if h*y == g*x:
                expected += [h/x, query*h/x]
            outcomes[len(expected)//2] += 1
            if expected:
                self.assertEqual(numbers(r), expected)
                self.assertEqual("b =" in r, h-x == g-y)
                self.assertEqual("k =" in r, h*y == g*x)
            else:
                self.assertTrue(r.startswith(("No solution.", "Розв’язку немає.")))
                a, b, c, d = numbers(r)
                self.assertCountEqual([a,b], [h-x,g-y])
                self.assertCountEqual([c,d], [h/x,g/y])
        self.assertEqual(outcomes, {0:48, 1:96, 2:48})

    def test_axes(self):
        for q, r in examples("park-axes"):
            x, y, z, u, v, w = numbers(q)
            if "from Q to P" in q or "від Q до P" in q:
                x, y, z, u, v, w = u, v, w, x, y, z
            if "north, east, down" in q or "північ, схід, униз" in q:
                # Convert endpoints separately, then subtract.
                p, end = (y,x,-z), (v,u,-w)
            else:
                p, end = (x,y,z), (u,v,w)
            self.assertEqual(numbers(r), [b-a for a,b in zip(p,end)] + [u-x,v-y,w-z])

    def test_copies(self):
        for q, r in examples("map-copies"):
            entries = re.findall(r"([A-E])=(\d+)", q)
            self.assertEqual(len(entries), 5)
            self.assertEqual(len(set(entries)), len(dict(entries)))
            # Direct covariance sum across all ordered pairs of rows.
            factor = F(sum(a == b for a,_ in entries for b,_ in entries), 25)
            mean = F(sum(int(v) for _,v in entries), 5)
            self.assertEqual(numbers(r)[0], mean)
            self.assertEqual(numbers(r)[-1], factor)
            self.assertCountEqual(re.findall(r"(\d+)²", r),
                                  list(map(str, Counter(a for a,_ in entries).values())))

    def test_grid(self):
        counts = Counter()
        for q, r in examples("time-grid"):
            step, start, lo, hi, *log = map(int, numbers(q))
            self.assertEqual(lo, start)
            closed = f"[{lo}, {hi}]" in q
            self.assertTrue(closed or f"[{lo}, {hi})" in q)
            expected = set(range(lo, hi+int(closed), step))
            actual = Counter(log)
            fields = [json.loads(s) for s in re.findall(r"\[[\d, ]*\]", r)]
            self.assertEqual(fields, [sorted(expected-set(actual)),
                                      sorted(t for t in actual if actual[t] > 1),
                                      sorted(set(actual)-expected)])
            self.assertEqual(numbers(r)[-1], len(expected))
            counts[closed, bool(any(fields))] += 1
        for closed in (False, True):
            self.assertEqual(counts[closed, False], 48)
            self.assertEqual(counts[closed, True], 96)

    def test_integrator(self):
        signs = Counter()
        for q, r in examples("signed-step"):
            u, v, t = numbers(q)
            a = (v-u)/t
            # Evaluate the position polynomial and use the turning point
            # to compute path length, independently of the area formula.
            def position(s):
                return u*s + a*s*s/2

            dx = position(t)
            turn = [-u/a] if a and 0 < -u/a < t else []
            positions = [0] + [position(s) for s in turn] + [dx]
            distance = sum(abs(x-y) for x,y in zip(positions, positions[1:]))
            error = u*t-dx
            self.assertEqual(numbers(r), [dx, *turn, distance, u*t, error])
            signs[(error > 0) - (error < 0)] += 1
        self.assertEqual(signs, {-1:84, 0:24, 1:84})


if __name__ == "__main__":
    unittest.main()
