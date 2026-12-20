"""Independent solutions from the printed bilingual tables and task wording."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
import re
import unittest

import conditional


def parse(prompt):
    intro, _, *data, question = prompt.splitlines()
    mode, = re.findall(r"\b[AB]\b", question)
    if question.startswith(("Force", "Для кожної")):
        task = "impose"
    elif "given a win" in question or "за умови виграшу" in question:
        task = "mode-given-win"
    elif "given that" in question or "за умови, що" in question:
        task = "win-given-mode"
    elif "and the card wins" in question or "і гра в ньому" in question:
        task = "joint"
    else:
        raise ValueError(question)
    cells = {}
    for line in data:
        n, preset, a, b = line.split(" | ")
        key = (preset, int(a), int(b))
        if key in cells or not n.isdigit():
            raise ValueError(line)
        cells[key] = int(n)
    if cells.keys() != set(product("AB", range(2), range(2))):
        raise ValueError("invalid card types")
    return mode, task, cells, "en" if intro.startswith("A game") else "uk"


def enumerate_cards(mode, task, cells):
    # Enumerate equally likely individual cards, then select the denominator
    # from the actual condition instead of using any generation parameters.
    eligible, wins = 0, 0
    observed = Counter()
    for (preset, a, b), count in cells.items():
        for _ in range(count):
            preset_wins = a if preset == "A" else b
            observed[preset, preset_wins] += 1
            if task == "win-given-mode" and preset != mode:
                continue
            if task == "mode-given-win" and not preset_wins:
                continue
            eligible += 1
            if task == "impose":
                wins += a if mode == "A" else b
            elif preset == mode and preset_wins:
                wins += 1
    return wins, eligible, observed


class TestCards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(conditional.rows())

    def check_answer(self, row):
        mode, task, cells, lang = parse(row["prompt"])
        self.assertEqual(row["lang"], lang)
        self.assertEqual(row["variant"].split("-", 2)[2], task)
        numerator, denominator, observed = enumerate_cards(mode, task, cells)
        text = row["response"]
        terms = re.findall(r" = ([\d +]+) = (\d+)\.", text)
        self.assertEqual(len(terms), 2)
        for (addends, total), target in zip(terms, (denominator, numerator)):
            self.assertEqual(sum(map(int, addends.split(" + "))), target)
            self.assertEqual(int(total), target)
        if not denominator:
            self.assertNotIn("P =", text)
            self.assertTrue(text.endswith("is undefined." if lang == "en" else "не визначена."))
            value = None
        else:
            value = Fraction(numerator, denominator)
            raw = f"{numerator}/{denominator}"
            equation = raw if raw == str(value) else f"{raw} = {value}"
            self.assertTrue(text.endswith(f"P = {equation}."))
        return mode, task, cells, observed, value

    def test_exact_from_rendered(self):
        self.assertEqual(len(self.rows), 2304)
        self.assertEqual(len({" ".join(r["prompt"].casefold().split()) for r in self.rows}), 2304)
        values = Counter()
        for row in self.rows:
            _, task, _, _, value = self.check_answer(row)
            values[task, value] += 1
        for task in ("mode-given-win", "win-given-mode"):
            self.assertEqual(values[task, None], 48)
            self.assertEqual(values[task, 0], 96)
        self.assertEqual(values["joint", 0], 144)
        self.assertEqual(values["impose", 0], 0)

    def test_translations_and_hidden_change(self):
        groups = defaultdict(dict)
        for row in self.rows:
            mode, task, cells, observed, value = self.check_answer(row)
            world = int(row["variant"].split("-")[1])
            groups[row["group"]][world, task, row["lang"]] = mode, cells, observed, value
        self.assertEqual(len(groups), 144)
        regular = 0
        for panel in groups.values():
            self.assertEqual(len(panel), 16)
            for (w, task, lang), record in panel.items():
                self.assertEqual(panel[w, task, "uk"], record)
                self.assertEqual(panel[w, "joint", lang][:3], record[:3])
                self.assertEqual(panel[1-w, task, lang][2], record[2])
                self.assertEqual(panel[1-w, task, lang][-1] != record[-1], task == "impose")
            mode, first, _, _ = panel[0, "joint", "en"]
            second = panel[1, "joint", "en"][1]
            for cell in first:
                if cell[0] == mode:
                    self.assertEqual(first[cell], second[cell])
            obs = panel[0, "win-given-mode", "en"][-1]
            if obs:
                lo, hi = sorted(panel[w, "impose", "en"][-1] for w in (0, 1))
                self.assertLess(lo, obs)
                self.assertLess(obs, hi)
                regular += 1
        self.assertEqual(regular, 108)

    def test_group_keys(self):
        signatures, results = {}, {}
        for row in self.rows:
            _, _, _, obs, value = self.check_answer(row)
            key = tuple(sorted(tuple(Fraction(obs[m, b], obs.total()) for b in range(2))
                               for m in "AB"))
            g = row["group"]
            self.assertEqual(signatures.setdefault(key, g), g)
            if value is not None and 0 < value < 1:
                self.assertEqual(results.setdefault(min(value, 1-value), g), g)
        self.assertEqual(len(signatures), 144)
        self.assertEqual(len(results), 108*5 + 36*2)

    def test_mutations(self):
        row = self.rows[0]
        broken = re.sub(r"P = .*", "P = 0.", row["response"])
        with self.assertRaises(AssertionError):
            self.check_answer(dict(row, response=broken))
        lines = row["prompt"].splitlines()
        lines[2] = lines[3]
        with self.assertRaises(ValueError):
            self.check_answer(dict(row, prompt="\n".join(lines)))
        empty = next(x for x in self.rows if x["response"].endswith("is undefined."))
        with self.assertRaises(AssertionError):
            self.check_answer(dict(empty, response=empty["response"].replace("undefined.", "0.")))
