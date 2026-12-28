from fractions import Fraction
from pathlib import Path
import random
import tempfile
import unittest

from audit import bucket, canonical, enumerate_hidden, propagate
from build import build, finite_count, probability, sampled, whole_percent, world_key
from score import read, score
from verify_text import verify


class ProbabilityTests(unittest.TestCase):
    def test_historical_math_and_latent_complements(self):
        direct = (7, ((1, 5), (2, 8), (3, 7)))
        root_flip = (3, ((5, 1), (2, 8), (3, 7)))
        middle_flip = (7, ((9, 5), (8, 2), (3, 7)))
        for chain in (direct, root_flip, middle_flip):
            self.assertEqual(propagate(chain), Fraction(4712, 10000))
            self.assertEqual(enumerate_hidden(chain), propagate(chain))
            self.assertEqual(canonical(chain), canonical(direct))
            self.assertEqual(bucket(propagate(chain)), 50)

    def test_finite_enumeration_and_factor_ablation(self):
        for axis in (0, 1):
            worlds = random.Random(axis)
            for _ in range(40):
                marginals, arms, denominator, values = sampled(worlds, "two_independent_factors", axis)
                self.assertNotEqual(whole_percent(values[0]), whole_percent(values[1]))
                self.assertEqual([finite_count(marginals, arm, denominator) for arm in arms], values)
                flat = list(marginals)
                flat[axis] = (1, 1)
                self.assertEqual(probability(flat, arms[0], denominator), probability(flat, arms[1], denominator))
                transposed = [[arm[i] for i in (0, 2, 1, 3)] for arm in arms]
                self.assertEqual(world_key(marginals[::-1], transposed, denominator),
                                 world_key(marginals, arms, denominator))
        self.assertEqual(whole_percent(Fraction(1, 8)), 13)

    def test_exact_and_reporting_score_separately(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("first", "second"):
                build(root / name, 2026122803, 1, 1)
            for artifact in (root / "first").iterdir():
                self.assertEqual(artifact.read_bytes(), (root / "second" / artifact.name).read_bytes())
            self.assertEqual(verify(root / "first"), {"train_rendered_matches": 24, "held_rendered_matches": 48})
            keys = list(read(root / "first" / "held-key.jsonl.gz"))
            inputs = list(read(root / "first" / "held-input.jsonl.gz"))
            self.assertEqual([row["id"] for row in keys], [row["id"] for row in inputs])
            self.assertTrue(all(set(row) == {"id", "prompt"} for row in inputs))
            ideal = [{"id": row["id"], "answer": f"{row['fraction']}\n{row['percent']}%"} for row in keys]
            self.assertEqual(score(keys, ideal)["all_languages_formats_and_arms_right"], 6)
            broken = [{"id": row["id"], "answer": f"{row['fraction']}\n101%"} for row in keys]
            summary = score(keys, broken)["rows"]["overall"]
            self.assertEqual(summary["exact_fraction_right"], len(keys))
            self.assertEqual(summary["whole_percent_right"], 0)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                score(keys, ideal + ideal[:1])


if __name__ == "__main__":
    unittest.main()
