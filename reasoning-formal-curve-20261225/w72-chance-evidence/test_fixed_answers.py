import math
import unittest

from build import HERE, read
from fixed_answers import CANDIDATES, normalized_scores, score


def synthetic(ident, choice):
    return dict(id=ident, log_scores={name: 0.0 if name == choice else None for name in CANDIDATES})


class FixedAnswersTest(unittest.TestCase):
    def test_normalization_at_extreme_log_probs_and_ties(self):
        raw = {name: None for name in CANDIDATES}
        raw["10 percent"] = -1200
        raw["100 percent"] = -1200 - math.log(3)
        weights, best, tie = normalized_scores(raw)
        self.assertAlmostEqual(weights[1], 0.75)
        self.assertAlmostEqual(weights[10], 0.25)
        self.assertEqual(best, 1)
        self.assertFalse(tie)
        raw["100 percent"] = -1200
        self.assertEqual(normalized_scores(raw)[1:], (1, True))

    def test_reject_corrupt_score_vectors(self):
        invalid = (
            {name: None for name in CANDIDATES},
            {"50 percent": 0.0},
            {name: float("nan") for name in CANDIDATES},
            {name: True for name in CANDIDATES},
            {name: -math.inf for name in CANDIDATES},
            {name: 1.0 for name in CANDIDATES},
        )
        for values in invalid:
            with self.subTest(values=values), self.assertRaises(ValueError):
                normalized_scores(values)

    def test_rounding_distance_ties_and_paired_missingness(self):
        keys = [
            dict(id="a", family="backward", depth=1, exact="17/20", answer="90 percent"),
            dict(id="b", family="backward", depth=1, exact="1", answer="100 percent"),
            dict(id="c", family="causal", depth=3, exact="0", answer="0 percent"),
        ]
        test = [synthetic("a", "80 percent"), synthetic("c", "0 percent")]
        baseline = [synthetic("a", "60 percent"), synthetic("b", "90 percent")]
        result = score(keys, test, baseline, include_rows=True)
        totals = result["cells"]["all"]
        self.assertEqual((totals["scored"], totals["missing"], totals["wrong_one_step"]), (2, 1, 1))
        self.assertEqual(totals["mean_expected_error_pp"], 2.5)
        self.assertEqual(totals["wrong_one_step_share"], 1.0)
        self.assertEqual(totals["matched_baseline"]["rows"], 1)
        self.assertEqual(totals["matched_baseline"]["candidate_minus_baseline_mae_pp"], -20.0)
        self.assertEqual(result["per_row"]["a"]["exact_percent"], 85.0)
        self.assertIsNone(result["cells"]["causal"]["wrong_one_step_share"])
        for bad in (test + test, [synthetic("unknown_id", "50 percent")]):
            with self.assertRaisesRegex(ValueError, "held ID"):
                score(keys, bad)

    def test_full_frozen_key_with_synthetic_one_hot_scores(self):
        keys = list(read(HERE / "data/held-key.jsonl.gz"))
        output = score(keys, [synthetic(r["id"], r["answer"]) for r in keys])["cells"]
        self.assertEqual(output["all"]["exact_argmax"], 684)
        self.assertEqual(output["backward"]["exact_argmax"], 264)
        self.assertEqual(output["causal"]["exact_argmax"], 180)
        self.assertEqual(output["independent-roots"]["exact_argmax"], 240)
        self.assertGreater(output["all"]["mean_expected_error_pp"], 0)
