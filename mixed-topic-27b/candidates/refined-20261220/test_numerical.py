"""Solve the printed problems independently of the generators."""
from collections import Counter, defaultdict
from fractions import Fraction as F
import re
import unittest

import numerical


NUMBER = r"(-?\d+(?:/\d+)?)"


def network_resistance(edges):
    """Inject one volt and solve the internal Kirchhoff current equations."""
    fixed = {"A": F(1), "B": F(0)}
    neighbours = defaultdict(list)
    for a, b, ohms in edges:
        neighbours[a].append((b, F(1, int(ohms))))
        neighbours[b].append((a, F(1, int(ohms))))
    unknown = sorted(neighbours.keys() - fixed.keys())
    matrix = []
    for node in unknown:
        weights = Counter()
        for other, conductance in neighbours[node]:
            weights[node] += conductance
            weights[other] -= conductance
        matrix.append([weights[n] for n in unknown] + [-weights["A"]])
    for i, row in enumerate(matrix):
        pivot = row[i]
        row[:] = [F(x, pivot) for x in row]
        for j, other in enumerate(matrix):
            if i != j:
                other[:] = [x - other[i]*y for x, y in zip(other, row)]
    volts = dict(fixed, **{n: row[-1] for n, row in zip(unknown, matrix)})
    current = sum(g*(1-volts[v]) for v, g in neighbours["A"])
    return 1/current


class TestNumerical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(numerical.rows())

    def examples(self, family):
        for row in self.rows:
            if row["family"] == family:
                yield row["prompt"], row["response"], row["group"]

    def test_membership(self):
        self.assertEqual(self.rows, list(numerical.rows()))
        self.assertEqual(len({r["prompt"] for r in self.rows}), len(self.rows))
        groups = defaultdict(list)
        for r in self.rows:
            groups[r["family"], r["group"]].append((r["variant"], r["lang"]))
        sizes = {"weighted-projection": 3, "resistor-network": 4, "virtual-map-scale": 3, "display-decay": 3}
        self.assertEqual(Counter(f for f, _ in groups), {name: 36 for name in sizes})
        for (family, _), members in groups.items():
            variants = set(v for v, _ in members)
            self.assertEqual(len(variants), sizes[family])
            self.assertCountEqual(members, [(v, lang) for v in variants for lang in ("en", "uk")])

    def test_projection(self):
        groups = {}
        for q, ans, group in self.examples("weighted-projection"):
            a, b, c = map(int, re.search(r"= (-?\d+)x² \+ \((-?\d+)\)x \+ \((-?\d+)\)", q).groups())
            self.assertEqual(groups.setdefault(abs(a), group), group)
            j = ("1", "x", "x²").index(re.search(r"w\(x\) = (\S+)\.", q).group(1))
            d, m = map(F, re.search(r"d = " + NUMBER + ", m = " + NUMBER, ans).groups())
            # A linear polynomial is the unique best approximation iff both
            # moments of the difference vanish. No determinant needed here.
            for n in (j, j+1):
                self.assertEqual((c-d)/(n+1) + (b-m)/(n+2) + F(a,n+3), 0)

    def test_network(self):
        groups = {}
        for q, ans, group in self.examples("resistor-network"):
            edges = re.findall(r"([A-D])–([A-D]) = (\d+) Ω", q)
            self.assertEqual(len(edges), 3)
            key = tuple(sorted(int(r) for _, _, r in edges))
            self.assertEqual(groups.setdefault(key, group), group)
            ohms = F(re.search(r"= " + NUMBER + r" Ω\.$", ans).group(1))
            self.assertEqual(ohms, network_resistance(edges))

    def test_maps(self):
        groups = {}
        for q, ans, group in self.examples("virtual-map-scale"):
            s, sx, sy, px, py = map(int, re.findall(r"\d+", q))
            w, h, area = map(F, re.findall(r"= " + NUMBER + r" [mм]", ans))
            self.assertEqual((s*sx*w, s*sy*h, w*h), (px, py, area))
            key = tuple(sorted((F(px,s), F(py,s))))
            self.assertEqual(groups.setdefault(key, group), group)

    def test_steps(self):
        groups, regimes = {}, set()
        for q, ans, group in self.examples("display-decay"):
            k, x, h = map(F, re.findall(NUMBER, q))
            self.assertEqual(groups.setdefault(k*h, group), group)
            r, first, second = map(F, re.search(
                r"r = [^=]+ = " + NUMBER + r"\. x₁ = " + NUMBER + ", x₂ = " + NUMBER, ans).groups())
            for before, after in ((x, first), (first, second)):
                if "forward Euler" in q or "явний метод" in q and "неявний" not in q:
                    sample = before
                elif "backward Euler" in q or "неявний метод" in q:
                    sample = after
                else:
                    self.assertRegex(q, "trapezoidal rule|метод трапецій")
                    sample = (before+after)/2
                self.assertEqual(after, r*before)
                self.assertEqual(after-before, -h*k*sample)
            regimes.add((r > 0, r == 0, abs(r) < 1, abs(r) == 1))
            if abs(r) < 1:
                self.assertRegex(ans, "tends to zero|прямує до нуля")
            elif abs(r) == 1:
                self.assertRegex(ans, "constant magnitude|модуль сталий")
            else:
                self.assertRegex(ans, "grows without bound|необмежено зростає")
        self.assertEqual(len(regimes), 5)

    def test_repair(self):
        for lang, prompt, unit, label in (
            ("en", "linear v(t): (t/s,v/(m/s))=((0,18),(5,9)); displacement=? m", "m", "Answer"),
            ("uk", "Швидкість лінійно змінюється від 18 м/с до 9 м/с за 5 с. Знайди переміщення в метрах.", "м", "Відповідь"),
        ):
            r = dict(split="train", topic="physics", language=lang, fact_group="F2", fact_namespace="math-train-20261111",
                     fact_key='{"a":18,"b":9,"c":5}', prompt=f"{prompt}\n{label}: ?",
                     response=f"Δx = (v₀ + v₁) * Δt / 2 = (18 + 9) * 5 / 2 = 135/2 {unit}\n{label}: 135/2 {unit}")
            new, ans, _ = numerical.repair(r)
            self.assertIn("x", new)
            self.assertEqual(ans, r["response"])
            for change in (dict(split="check"), dict(prompt=new), dict(response="?"), dict(topic="values"), dict(fact_group="F3")):
                self.assertIsNone(numerical.repair({**r, **change}))


if __name__ == "__main__":
    unittest.main()
