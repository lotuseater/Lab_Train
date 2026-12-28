import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import HoldoutIndex, TextBudget, choose_groups, expected_multiplicities, original_group, scope


class CandidateTests(unittest.TestCase):
    def test_reader_retains_prompt_tail_and_answer_prefix(self):
        row = TextBudget(260, 214)
        self.assertEqual(row.at(384), (192, 192, True))
        self.assertFalse(row.complete(384))
        self.assertTrue(row.complete(512))
        self.assertFalse(TextBudget(1, 3).at(160)[2])

    def test_translation_suffix_and_scope(self):
        row = {"id": "p1", "group_id": "skills/demo/en", "topic": "logic"}
        twin = {"id": "p2", "group_id": "skills/demo/uk"}
        self.assertEqual(original_group(row), original_group(twin))
        self.assertEqual(scope("topics21", row), "short-reasoning")
        self.assertIsNone(scope("topics21", {**row, "topic": "flight-simulation"}))

    def test_holdout_exact_group_and_near(self):
        prompt = ("The volunteer at the front desk received a yellow envelope from Maria "
                  "immediately before lunch and put it in the cabinet.")
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "held.jsonl"
            path.write_text(json.dumps({"id": "hold", "group": "demo/en", "prompt": prompt}) + "\n")
            held = HoldoutIndex({"held": path})
            row = {"id": "train", "group_id": "other", "prompt": prompt, "response": "The cabinet."}
            self.assertEqual(held.collision(row), "held-exact")
            self.assertEqual(held.collision({**row, "group_id": "demo/uk"}), "held-id-or-group")
            self.assertEqual(held.collision({**row, "prompt": prompt.replace("yellow", "green")}), "held-near")
            self.assertIsNone(held.collision({**row, "prompt": "Draw seven nested circles."}))

    def test_group_sampling_keeps_bilingual_units(self):
        pool = {name: [(None, None, {"language": lang}, None) for lang in langs]
                for name, langs in {"both": ["en", "uk"], "english": ["en"], "ukrainian": ["uk"],
                                    "other-en": ["en"], "other-uk": ["uk"]}.items()}
        selection = choose_groups("language", pool, pool, 3)
        self.assertIn("both", selection)
        remaining = {pool[group][0][2]["language"] for group in selection if group != "both"}
        self.assertEqual(remaining, {"en", "uk"})

    def test_expected_repeats(self):
        counts = expected_multiplicities(4000, 8000)
        self.assertAlmostEqual(sum(counts.values()), 4000, places=2)
        self.assertGreater(counts["0"], 500)
        self.assertLess(counts["0"], 600)


if __name__ == "__main__":
    unittest.main()
