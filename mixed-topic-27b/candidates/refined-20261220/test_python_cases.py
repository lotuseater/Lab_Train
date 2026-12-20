"""Only newly written functions and exercises. No input files or corpus programs."""

from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO
from itertools import permutations, product
import unittest

import python_cases as pc


class TestPythonCases(unittest.TestCase):
    def test_zip(self):
        rows = list(pc.rows())
        self.assertEqual(len(rows), 114)
        self.assertEqual(len({r["prompt"] for r in rows}), 114)
        groups = defaultdict(dict)
        for r in rows:
            program = r["prompt"].split("```python\n")[1].removesuffix("\n```")
            out = StringIO()
            with redirect_stdout(out):
                exec(program, {})
            result = out.getvalue().strip()
            self.assertEqual(result, r["response"].split("`")[1])
            groups[r["group"]][r["lang"], r["variant"]] = (program, result)
        self.assertEqual(len(groups), 19)
        for g, cases in groups.items():
            self.assertEqual(len(cases), 6)
            self.assertEqual(len({x[1] for x in cases.values()}), 1 if g.endswith("-0") else 3)
            for variant in ("first", "second", "longest"):
                self.assertEqual(cases["en", variant], cases["uk", variant])

    def test_replacements(self):
        self.assertEqual(set(pc._PINS), {f"mbpp-train-{n}" for n in pc._FIXES})
        self.assertIsNone(pc.repair({}))
        ns = {}
        for _, _, program in pc._FIXES.values():
            exec(program, ns)
        self.assertEqual(ns["No_of_cubes"](5, 2), 64)
        self.assertEqual(ns["No_of_cubes"](2, 4), 0)
        lists = [list(p) for n in range(4) for p in product(range(3), repeat=n)]
        for a, b in product(lists, repeat=2):
            x, y = a[:], b[:]
            self.assertEqual(ns["are_Equal"](x, y, len(a), len(b)), sorted(a) == sorted(b))
            self.assertEqual((x, y), (a, b))
        for name in ("validity_triangle", "is_triangleexists"):
            for angles in ((0, 90, 90), (-10, 80, 110), (60, 50, 90), (90, 45, 45), (30, 50, 100)):
                self.assertEqual(ns[name](*angles), all(0 < n < 180 for n in angles) and sum(angles) == 180)
        for sides, label in (((1, 0, 1), "Invalid"), ((1, 2, 3), "Invalid"),
                             ((3, 4, 5), "Right-angled Triangle"), ((2, 2, 2), "Acute-angled Triangle"),
                             ((2, 3, 4), "Obtuse-angled Triangle")):
            for p in permutations(sides):
                self.assertEqual(ns["check_Type_Of_Triangle"](*p), label)
        self.assertTrue(ns["check_monthnumb"]("August"))
        self.assertFalse(ns["check_monthnumb"]("Augest"))
        for a, b in product((0, 1, -1, 9, 10, 99, -12, 100, 10**340), repeat=2):
            self.assertEqual(ns["same_Length"](a, b), len(str(abs(a))) == len(str(abs(b))))
        for n in range(7):
            for chars in product("abc", repeat=n):
                s = "".join(chars)
                self.assertEqual(ns["is_Two_Alter"](s), len(set(s)) == 2 and
                                 all(x != y for x, y in zip(s, s[1:])))
        self.assertEqual(ns["check"]("SEEquoiaL"), "accepted")
        self.assertEqual(ns["check"]("AaEeI"), "not accepted")


if __name__ == "__main__":
    unittest.main()
