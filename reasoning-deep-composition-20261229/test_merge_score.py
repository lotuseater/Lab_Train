from collections import Counter
from hashlib import sha256
import unittest

from merge_score import HERE, KEY_PINS, LEDGER, LEDGER_PIN, evaluate, load, strata, VERDICTS


class MergeScoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        module = load("w72-tollens")
        cls.keys = {name: list(module.read(HERE / "data" / f"{name}-key.jsonl.gz")) for name in KEY_PINS}
        cls.ledger = list(module.read(LEDGER))

    def test_frozen_class_denominators(self):
        self.assertEqual(sha256(LEDGER.read_bytes()).hexdigest(), LEDGER_PIN)
        expected = {
            "pilot": ({4: 3, 5: 4}, {4: 2, 5: 2}, {4: 19, 5: 18}),
            "confirmation": ({4: 32, 5: 40}, {4: 24, 5: 32}, {4: 144, 5: 128}),
        }
        for split, keys in self.keys.items():
            path = HERE / "data" / f"{split}-key.jsonl.gz"
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), KEY_PINS[split])
            by_class = strata(split, keys, self.ledger)
            for name, counts in zip(("specific-merge-required", "alternative-merge-required",
                                     "merge-not-certified"), expected[split], strict=True):
                self.assertEqual(Counter(r["depth"] for r in by_class[name]
                                         if r["language"] == "en" and r["intact"]), counts)

    def test_both_right_and_matched_comparison(self):
        keys = self.keys["pilot"]
        gold = [dict(id=r["id"], answer=VERDICTS[r["language"]][r["answer"]]) for r in keys]
        always_unknown = [dict(id=r["id"], answer=VERDICTS[r["language"]]["unknown"]) for r in keys]
        report = evaluate("pilot", keys, self.ledger, gold, always_unknown)
        self.assertEqual(report["overall"]["bilingual_worlds_complete"], 48)
        specific = report["by_merge"]["specific-merge-required"]
        self.assertEqual(specific["paired_vs_baseline"]["depth-4"]["candidate_only"], 3)
        self.assertEqual(specific["paired_vs_baseline"]["depth-5"]["candidate_only"], 4)
        self.assertEqual(specific["by_language_depth_gold"]["uk/depth-4/unknown"]["correct"], 3)
        result = evaluate("pilot", keys, self.ledger, gold[:-1], gold)
        self.assertEqual(sum(row.get("missing", 0) for row in result["overall"]["paired_vs_baseline"].values()), 1)

    def test_reject_duplicate_or_missing_certificates(self):
        keys = self.keys["pilot"]
        active = [r for r in self.ledger if r["source"] == "deep/pilot" and r["answer"] != "unknown"]
        for ledger in (active[:-1], active + active[:1]):
            with self.assertRaises(ValueError):
                strata("pilot", keys, ledger)
