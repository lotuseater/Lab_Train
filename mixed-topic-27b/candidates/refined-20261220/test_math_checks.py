"""Independent checks from printed expressions and archival records."""
from collections import Counter, defaultdict
from fractions import Fraction as F
import gzip
import io
import json
from pathlib import Path
import re
import unittest

import math_checks as mc


def quadratic(text, var):
    """Read the polynomial as a list of coefficients, descending powers."""
    match = re.fullmatch(r"(-?\d+)" + var + r"²(?: ([+-]) (\d+)" + var + r")?(?: ([+-]) (\d+))?", text)
    a, s, b, t, c = match.groups()
    return int(a), int(s+b) if b else 0, int(t+c) if c else 0


def archive():
    root = Path(__file__).resolve().parents[1]
    with gzip.open(root/"practice-20261220/changes.jsonl.gz") as log:
        omitted = {r["id"] for r in map(json.loads, log) if r["action"] == "exclude"}
    parts = sorted((root/"all-topics-20261215/release").glob("train.jsonl.gz.part*"))
    with gzip.open(io.BytesIO(b"".join(p.read_bytes() for p in parts))) as rows:
        for raw in rows:
            if b'"fact_group":"F' in raw or b'"fact_group":"M3"' in raw:
                r = json.loads(raw)
                if r["id"] not in omitted:
                    yield r


class MathChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(mc.rows())

    def test_group_integrity(self):
        self.assertEqual(self.rows, list(mc.rows()))
        self.assertEqual(len({" ".join(r["prompt"].casefold().split()) for r in self.rows}), 792)
        groups = defaultdict(list)
        for r in self.rows:
            groups[r["family"], r["group"]].append((r["lang"], r["variant"]))
        self.assertEqual(Counter(f for f, g in groups), {"hinge-equilibrium":36, "rational-limits":36})
        for (family, group), pairs in groups.items():
            variants = {v for lang, v in pairs}
            self.assertEqual(len(variants), 6 if family == "rational-limits" else 5)
            self.assertCountEqual(pairs, [(lang, v) for lang in ("uk","en") for v in variants])

    def test_archive(self):
        count, seen = Counter(), set()
        for r in archive():
            kind = r["fact_group"]
            answer = r["response"].splitlines()[-1].split(": ")[1]
            if kind == "M3":
                x, a, b, c, root = map(int, re.fullmatch(
                    r"lim\(x->(\d+)\) \((\d+)\*x\^2\+(\d+)\*x-(\d+)\)/\(x-(\d+)\) = \?",
                    r["prompt"].splitlines()[0]).groups())
                self.assertEqual(x, root)
                self.assertEqual(a*x*x + b*x, c)
                self.assertEqual(int(answer), 2*a*x+b)
                count[kind] += 1
                continue
            if kind == "F2":
                self.assertIsNone(mc.repair(r))
                continue
            new, same, why = mc.repair(r)
            count[kind] += 1
            self.assertNotIn(new, seen)
            seen.add(new)
            self.assertEqual((same,why), (r["response"], "describe-"+kind.lower()))
            for change in (dict(prompt=new),dict(response="0"),dict(split="check"),
                           dict(topic="politics"),dict(topic="values"),dict(source="unreviewed")):
                self.assertIsNone(mc.repair(dict(r, **change)))
            nums = list(map(int, re.findall(r"\d+", new)))
            if kind == "F4":
                x, y, u, v = nums
                dx, dy = map(int, re.findall(r"-?\d+", answer))
                self.assertEqual((x+dx,y+dy), (u,v))
            else:
                y = F(answer.split()[0])
                if kind == "F6":
                    self.assertIn("F_1*l_1=F_2*l_2", r["prompt"])
                    self.assertNotIn("=", new.replace(f"F₁ = {nums[0]}", ""))
                    f, left, right = nums
                    self.assertEqual(f*left, y*right)
                elif kind == "F3":
                    v0, a, t = nums
                    self.assertEqual((y-v0)/t, a)
                else:
                    self.assertEqual(y/nums[0], nums[1])
        self.assertEqual(count, {"F1":76,"F3":106,"F4":112,"F5":112,"F6":112,"M3":85})

    def test_limits(self):
        centers, counts = {}, Counter()
        for r in self.rows:
            if r["topic"] != "mathematics":
                continue
            body, response = r["prompt"], r["response"]
            raw, shift, p = re.match(r"f\(x\) = \((.*?)\)/\((x [+-] \d+)\)(²?)\.", body).groups()
            center = int(re.search(r"x = (-?\d+)\.", body)[1])
            self.assertEqual(center, -int(shift[2:].replace(" ", "")))
            self.assertEqual(centers.setdefault(center, r["group"]), r["group"])
            a, b, c = quadratic(raw, "x")
            shifted, exp = re.match(r"h = " + re.escape(shift) + r"\. f\(x\) = \((.*?)\)/h(²?)\.", response).groups()
            self.assertEqual(exp, p)
            d, e, f = quadratic(shifted, "h")
            for h in (-1,0,1):
                x = center + h
                self.assertEqual((a*x+b)*x+c, (d*h+e)*h+f)
            # Synthetic division stops exactly at a nonzero remainder.
            coeff = [a,b,c]
            power = 2 if p else 1
            while power:
                div = [coeff[0]]
                for n in coeff[1:]:
                    div.append(div[-1]*center+n)
                if div[-1]:
                    break
                coeff = div[:-1]
                power -= 1
            value = 0
            for n in coeff:
                value = value*center+n
            def limit(side):
                if power == 0:
                    return str(value)
                return "+∞" if value*side**power > 0 else "−∞"
            left, right = limit(-1), limit(1)
            if power:
                self.assertIn(f" {value}/h" + ("²." if power == 2 else "."), response)
            self.assertEqual(re.findall(r"(?:limit|границя) = ([^.]+)\.", response),
                             [left,right] + ([left] if left == right else []))
            if left != right:
                self.assertTrue(response.endswith(("does not exist.", "немає.")))
            counts[power] += 1
        self.assertEqual(counts, {0:216, 1:144, 2:72})
        self.assertEqual(len(centers), 36)

    def test_hinge(self):
        geometries, results = {}, defaultdict(list)
        for r in self.rows:
            if r["topic"] != "physics":
                continue
            zero, a, x1, b, x2, x3 = map(int, re.findall(r"-?\d+", r["prompt"]))
            self.assertTrue(x1 < zero == 0 < x2)
            key = tuple(sorted((-x1, x2)))
            self.assertEqual(geometries.setdefault(key, r["group"]), r["group"])
            text = r["response"]
            self.assertIn(f"({-x1} × {a} − {x2} × {b}) + ({x3})F = 0.", text)
            # Sum moments about the first load instead of the hinge.
            def moment(force):
                support = a+b-force
                return -x1*support - b*(x2-x1) + force*(x3-x1)
            if x3:
                value = F(re.search(r" = (-?[\d/]+) [NН]\.$", text)[1])
                self.assertEqual(moment(value), 0)
                self.assertNotEqual(moment(value+1), 0)
                result = (value > 0) - (value < 0)
            else:
                self.assertEqual(moment(0), moment(1))
                if moment(0):
                    self.assertTrue(text.endswith(("No solution.", "Розв’язку немає.")))
                    self.assertIn(f" {moment(0)} ", text)
                    result = "none"
                else:
                    self.assertTrue(text.endswith(("Every real F works.", "будь-яке дійсне F.")))
                    result = "all"
            results[r["group"],r["lang"]].append(result)
        self.assertEqual(len(geometries), 36)
        for cases in results.values():
            self.assertCountEqual(cases, [-1,0,1,"all","none"])


if __name__ == "__main__":
    unittest.main()
