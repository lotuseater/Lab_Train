import unittest

from witness import LABELS, inspect, panel, score, source
from score import score as direction_score


class WitnessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = panel()
        cls.gold = [dict(id=i, answer=label) for i, (_, _, _, label) in cls.rows.items()]

    def test_oracle(self):
        self.assertEqual(len(self.rows), 864)
        self.assertEqual(score(self.rows, self.gold[::-1]), dict(
            base_correct=288, all_three_correct=288,
            flip=432, flip_both_correct=432, invariant=144, invariant_both_correct=144))

    def test_ignoring_readings(self):
        outputs, original = [], []
        for ident, (prompt, name, variant, _) in self.rows.items():
            lang, verdict, _ = inspect(prompt)
            label = LABELS[lang][verdict]
            outputs.append(dict(id=ident, answer=label))
            if not variant:
                original.append(dict(id=name, answer=label))
        base = direction_score(list(source("key").values()), original)
        self.assertEqual(base["pairs"]["direction/flip"]["both_correct"], 144)
        self.assertEqual(score(self.rows, outputs), dict(
            base_correct=288, all_three_correct=72,
            flip=432, flip_both_correct=0, invariant=144, invariant_both_correct=144))

    def test_bad_ids(self):
        for rows in [self.gold[:-1], self.gold + self.gold[:1],
                     self.gold + [dict(id="unknown", answer="true")]]:
            with self.assertRaises(ValueError):
                score(self.rows, rows)
