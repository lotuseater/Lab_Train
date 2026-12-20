"""Read historical records as data only. Execute the newly authored references."""
from collections import Counter
from itertools import combinations, product
import math
import unittest

import program_review as pr


class TestWatchers(unittest.TestCase):
    def test_archive(self):
        counts = Counter()
        seen = set()
        for r in pr.archive_watchers():
            prompt, response, reason = pr.repair(r)
            self.assertEqual(reason, "review-answer-format")
            self.assertEqual(response, r["response"])
            self.assertTrue(prompt.startswith(pr.INSTRUCTION))
            self.assertFalse(prompt.endswith("\nFLAG:"))
            self.assertEqual(prompt[len(pr.INSTRUCTION):], r["prompt"][len(pr.START):-len(pr.TAIL)])
            self.assertIsNone(pr.repair(dict(r, prompt=prompt)))
            self.assertNotIn(prompt, seen)
            seen.add(prompt)
            flag, rule, fix = response.splitlines()
            counts[flag] += 1
            if flag == "FLAG: no":
                self.assertEqual((rule, fix), ("RULE: NONE", "FIX: N/A"))
            else:
                self.assertIn("\n" + rule.removeprefix("RULE: ") + ".", prompt.split("NOW CHECK THIS RUN")[0])
                self.assertTrue(fix.startswith("FIX: ") and fix != "FIX: N/A")
        self.assertEqual(counts, {"FLAG: yes":523, "FLAG: no":532})

    def test_drift(self):
        row = next(pr.archive_watchers())
        for change in (dict(topic="values"), dict(topic="politics"), dict(split="check"),
                       dict(id="alien"), dict(source="other"), dict(author="other"),
                       dict(prompt=row["prompt"].replace("ON SCREEN", "ON SCREEN ")),
                       dict(response=row["response"]+".")):
            self.assertIsNone(pr.repair(dict(row, **change)))


def take_ends(xs, last=None):
    """Examine all legal left/right removal paths."""
    if not xs:
        return True
    return ((last is None or xs[0] >= last) and take_ends(xs[1:], xs[0])
            or (last is None or xs[-1] >= last) and take_ends(xs[:-1], xs[-1]))


def words(alphabet, length):
    for n in range(length+1):
        yield from product(alphabet, repeat=n)


class TestReplacements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.functions = {}
        for number, (_, _, code) in pr.REVISED.items():
            scope = {}
            exec(code, scope)
            defined = [v for v in scope.values() if callable(v) and hasattr(v, "__code__")]
            if len(defined) != 1:
                raise AssertionError(number)
            cls.functions[number], = defined

    def test_sources(self):
        self.assertEqual(len(pr.PINS), 19)
        self.assertEqual(set(pr.PINS), {f"mbpp-train-{n}" for n in self.functions})
        changed = dict(source=pr.MBPP, source_id="mbpp-train-899", language="en", topic="python",
                       split="train", prompt="changed", response="changed")
        self.assertIsNone(pr.repair(changed))
        self.assertIsNone(pr.repair(dict(changed, topic="values")))

    def test_selection(self):
        f = self.functions
        for seq in words((-3, 0, 2), 5):
            n = len(seq)
            masks = [bits for bits in product((0, 1), repeat=n)]
            sums = [(sum(a*b for a,b in zip(seq, bits)), "".join(map(str, bits))) for bits in masks]
            self.assertEqual(f[661](seq,n), max(total for total,b in sums if "111" not in b))
            self.assertEqual(f[895](seq), max((total for total,b in sums if "1" in b and "11" not in b),
                                              default=None))
            self.assertEqual(f[899](seq,n), take_ends(seq))
            if n:
                _, _, _, length = max((sum(seq[i:j]), -j, -i, j-i)
                                      for i,j in combinations(range(n+1), 2))
                self.assertEqual(f[836](seq,n), length)
        self.assertEqual(f[661]([10**500, 3, 2], 3), 10**500+3)
        self.assertEqual(f[836]([-10**60, -10**50, 0],3), 1)

    def test_distinct_runs_and_jumps(self):
        f = self.functions
        for seq in words(range(4), 5):
            n = len(seq)
            subsets = [a for k in range(1, n+1) for a in combinations(seq, k)]
            for span in (0, 1, 3):
                best = max((len(a) for a in subsets if max(a)-min(a) <= span), default=0)
                self.assertEqual(f[702](seq,n,span), n-best)
            consecutive = [len(set(a)) for a in subsets if len(set(a)) == max(a)-min(a)+1]
            self.assertEqual(f[863](seq,n), max(consecutive,default=0))
            if n:
                dist = [0] + [math.inf]*(n-1)
                for i in range(n):
                    for j in range(i+1, min(n, i+seq[i]+1)):
                        dist[j] = min(dist[j], dist[i]+1)
                self.assertEqual(f[689](seq,n), dist[-1])

    def test_numbers_and_indices(self):
        f = self.functions
        for n in (0, 1, 9, 23, 250, 999, 1000):
            self.assertEqual(f[657](n), int(str(math.factorial(n))[0]))
        for n in (0, 1, 10, 48, 54, 1<<1500):
            self.assertEqual(f[957](n), bin(n)[::-1].find("1")+1)
            self.assertIs(type(f[957](n)), int)
        for n in range(16):
            # k double-horizontal blocks and n-2k vertical dominoes.
            self.assertEqual(f[960](n), sum(math.comb(n-k,k) for k in range(n//2+1)))
        self.assertEqual(f[908]([-1]*501+[int("501")],502), 501)
        self.assertEqual(f[908]([-1, 1, 2],3), 1)
        self.assertEqual(f[908]([1, 1, 1],3), 1)
        self.assertEqual(f[908]([1, 2, 3],3), -1)
        self.assertEqual(f[881]([-1, 6, 1, 8]), 5)
        self.assertIsNone(f[881]([2, 8]))
        self.assertIsNone(f[881]([]))

    def test_strings(self):
        f = self.functions
        self.assertEqual(f[868]("one  seven\ttwo   "),3)
        self.assertEqual(f[868](" \t\n"),0)
        self.assertEqual(f[829]("aabbc"),"c")
        self.assertEqual(f[829]("xyzz"),"x")
        self.assertIsNone(f[829]("xyz"))
        for chars in words("ab", 5):
            text = "".join(chars)
            for block in ("","a","ab","ba","aba"):
                possible = bool(block) and any(text == block*n for n in range(1,6))
                self.assertEqual(f[874](text,block), possible)
            for d in range(-12,13):
                rotated = "".join(text[(i+d) % len(text)] for i in range(len(text)))
                self.assertEqual(f[973](text,d), rotated)
            if text:
                for char in "abc":
                    self.assertEqual(f[684](text,char), (10*text)[:10].count(char))

    def test_roots_and_intervals(self):
        f = self.functions
        for a,b,c in product((-2,-1,1,2),range(-3,4),range(-5,6)):
            disc = b*b - 4*a*c
            self.assertEqual(f[840](a,b,c), "Yes" if disc>0 and not b else "No")
        intervals = [(i,j) for i in range(4) for j in range(i,4)]
        for slots in words(intervals, 3):
            expected = max(sum(lo<=t<=hi for lo,hi in slots) for t in range(4))
            self.assertEqual(f[846]([a for a,_ in slots], [b for _,b in slots], len(slots)),expected)
        with self.assertRaises(ValueError):
            f[846]([5,6,7,8], [4,3,2,1], 4)


if __name__ == "__main__":
    unittest.main()
