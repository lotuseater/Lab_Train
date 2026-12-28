import unittest

from witness import LABELS, compare, inspect, panel, score, source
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

    def test_world_paired_comparison(self):
        keys = source("key")
        world = next(iter(keys.values()))["group_id"]
        affected = {
            ident
            for ident, (_, name, _, _) in self.rows.items()
            if keys[name]["group_id"] == world
        }
        self.assertEqual(len(affected), 48)
        miss_one_world = [
            {**p, "answer": ""} if p["id"] in affected else p for p in self.gold
        ]
        report = compare(self.rows, self.gold[::-1], miss_one_world)
        self.assertEqual(report["worlds"], 18)
        self.assertEqual(report, compare(self.rows, self.gold, miss_one_world[::-1]))
        totals = {"base": 288, "flip": 432, "invariant": 144, "complete_triplet": 288}
        for name, total in totals.items():
            metric = report["metrics"][name]
            self.assertEqual(metric["candidate"], {"correct": total, "total": total})
            self.assertEqual(
                metric["reference"], {"correct": total - total // 18, "total": total}
            )
            self.assertAlmostEqual(metric["delta_percentage_points"], 100 / 18)
            lo, hi = metric["paired_world_ci95_percentage_points"]
            self.assertEqual(lo, 0)
            self.assertAlmostEqual(hi, 3 * 100 / 18)
        tie = compare(self.rows, self.gold, self.gold)
        self.assertTrue(all(m["paired_world_ci95_percentage_points"] == [0, 0]
                            for m in tie["metrics"].values()))

    def test_bad_ids(self):
        for rows in [self.gold[:-1], self.gold + self.gold[:1],
                     self.gold + [dict(id="unknown", answer="true")]]:
            with self.assertRaises(ValueError):
                score(self.rows, rows)
