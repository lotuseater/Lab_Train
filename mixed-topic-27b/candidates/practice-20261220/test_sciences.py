"""Read the rendered questions and answers, without using generator parameters."""

from collections import Counter, defaultdict
from fractions import Fraction as F
import re
import unittest

import sciences


def numbers(text):
    return list(map(F, re.findall(r"-?\d+(?:/\d+)?", text)))


class ScienceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(sciences.rows())

    def family(self, name):
        return (r for r in self.rows if r["family"] == name)

    def test_inventory(self):
        self.assertEqual(self.rows, list(sciences.rows()))
        self.assertEqual(len({r["prompt"].casefold() for r in self.rows}), 960)
        self.assertEqual(Counter((r["topic"], r["lang"]) for r in self.rows),
                         {(t, l): 240 for t in ("mathematics", "physics") for l in ("en", "uk")})
        variants = {
            "graph-curvature": {"flat", "gentle", "steep"},
            "linear-systems": {"dependent", "inconsistent", "unique"},
            "frame-rotation": {"vector-cw", "vector-ccw", "axes-cw", "axes-ccw"},
            "travel-distance": {"steady-sign", "reversal"},
        }
        for family, cases in variants.items():
            groups = defaultdict(dict)
            for r in self.family(family):
                groups[r["group"]][r["variant"], r["lang"]] = r
            self.assertEqual(len(groups), 40)
            for group in groups.values():
                self.assertEqual(set(group), {(v, l) for v in cases for l in ("en", "uk")})
                for variant in cases:
                    en, uk = group[variant, "en"], group[variant, "uk"]
                    self.assertEqual(sorted(numbers(en["prompt"])), sorted(numbers(uk["prompt"])))
                    self.assertEqual(numbers(en["response"]), numbers(uk["response"]))

    def test_curvature_by_centered_differences(self):
        for r in self.family("graph-curvature"):
            a, b, c, h = numbers(r["prompt"])

            def f(x):
                return a*x*x + b*x + c

            # Exact first and second differences for a quadratic, no rounding.
            slope = (f(h+1) - f(h-1))/2
            second = f(h+1) - 2*f(h) + f(h-1)
            self.assertEqual(r["group"], f"graph-curvature-{abs(a)}")
            self.assertGreater(abs(a), 19)
            self.assertIn(f"= {slope}, y″ = {second}.", r["response"])
            norm, result = numbers(r["response"])[-2:]
            self.assertEqual(norm**2, 1+slope**2)
            self.assertGreater(result, 0)
            self.assertEqual(result**2 * (1+slope**2)**3, second**2)
            self.assertEqual(r["variant"], "flat" if not slope else "gentle" if abs(slope) < 1 else "steep")

    def test_solutions_by_substitution_and_rank(self):
        for r in self.family("linear-systems"):
            a, c, b, d, e = numbers(r["prompt"])
            self.assertEqual(r["group"], f"linear-systems-{a}-{c}")
            ans = r["response"]
            if d != a*b:
                self.assertEqual(r["variant"], "unique")
                self.assertIn(f"{d-a*b}y = {e-b*c}.", ans)
                y, x = numbers(ans)[-2:]
                self.assertEqual(x + a*y, c)
                self.assertEqual(b*x + d*y, e)
            elif e != b*c:
                self.assertEqual(r["variant"], "inconsistent")
                self.assertIn(f"0 = {e-b*c}.", ans)
                self.assertTrue(ans.endswith(("No solution.", "Розв’язків немає.")))
            else:
                self.assertEqual(r["variant"], "dependent")
                self.assertTrue(ans.endswith(f"(x, y) = ({c} − {a}t, t), t ∈ ℝ."))

    def test_rotations_by_complex_multiplication(self):
        for r in self.family("frame-rotation"):
            prompt = r["prompt"]
            ax, ay, bx, by, angle = map(int, numbers(prompt))
            self.assertEqual(angle, 90)
            v = complex(bx-ax, by-ay)
            p, q = sorted((abs(bx-ax), abs(by-ay)), reverse=True)
            self.assertGreater(p, 20)
            self.assertEqual(r["group"], f"frame-rotation-{p}-{q}")
            positive = "counterclockwise" in prompt or "проти" in prompt
            axes = "Rotate the axes" in prompt or "Поверни осі" in prompt
            self.assertEqual(r["variant"], ("axes" if axes else "vector") + ("-ccw" if positive else "-cw"))
            z = 1j if positive else -1j
            answer = v/z if axes else v*z
            x, y, u, w = map(int, numbers(r["response"]))
            self.assertEqual(complex(x, y), v)
            self.assertEqual(complex(u, w), answer)

    def test_motion_by_position_extrema(self):
        for r in self.family("travel-distance"):
            if r["lang"] == "en":
                u, v, duration = numbers(r["prompt"])
            else:
                u, duration, v = numbers(r["prompt"])
            p, q = sorted((abs(u), abs(v)))
            self.assertEqual(r["group"], f"travel-distance-{p}-{q}")
            acceleration = (v-u)/duration

            def position(t):
                return u*t + acceleration*t*t/2

            dx = position(duration)
            answer = r["response"]
            self.assertIn(f"= {dx} m. s =", answer)
            if acceleration and 0 < -u/acceleration < duration:
                self.assertEqual(r["variant"], "reversal")
                turning = position(-u/acceleration)
                distance = abs(turning) + abs(dx-turning)
                self.assertEqual(numbers(answer)[0], -u/acceleration)
                self.assertEqual(numbers(answer)[-3:-1], [abs(turning), abs(dx-turning)])
            else:
                self.assertEqual(r["variant"], "steady-sign")
                distance = abs(dx)
            self.assertTrue(answer.endswith(f"= {distance} m."))


if __name__ == "__main__":
    unittest.main()
