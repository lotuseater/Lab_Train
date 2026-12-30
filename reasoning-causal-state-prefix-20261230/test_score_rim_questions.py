import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from score_rim import PACKS
from score_rim_questions import Question, complete_pairs, load_pack, load_scores, report, run_rows


class QuestionPairTest(unittest.TestCase):
    def test_registered_support_at_cap_32(self):
        root = Path(__file__).resolve().parent.parent
        for pack, expected in (
            ("state-held", (384, 192, 48, 90)),
            ("counts-held", (64, 32, 8, 32)),
        ):
            with self.subTest(pack=pack):
                rows = load_pack(root / PACKS[pack] / "data", 32)
                pairs = complete_pairs(rows)
                self.assertEqual(
                    (len(rows), len(pairs), len({rows[a].world for a, _ in pairs}),
                     sum(rows[a].answer != rows[b].answer for a, b in pairs)),
                    expected,
                )

    def test_pairing_and_world_weighted_interval(self):
        first = Question("held-test-persistent-en", "a", "test", "persistent",
                         "en", "base", 0, "Which room?", "lobby")
        edit = replace(first, variant="edit", answer="office")
        second = replace(first, position=1)
        other = replace(first, world="b")
        rows = [first, edit, second, replace(second, variant="edit"),
                other, replace(other, variant="edit"),
                replace(other, position=1), replace(other, position=1, variant="edit", text="Where?")]
        scores = {"direct": dict(enumerate([0, 1, 1, 0, 1, 1, 1, 1])),
                  "loop": dict(enumerate([1, 1, 1, 1, 1, 0, 1, 1]))}
        result = report(rows, scores)
        self.assertEqual(result["unpaired_rows"], 2)
        self.assertEqual(result["groups"]["changed"]["pairs"], 1)
        self.assertEqual(result["groups"]["equal"]["pairs"], 2)
        self.assertEqual(result["groups"]["all"]["worlds"], 2)
        self.assertEqual(result["groups"]["all"]["both_correct"]["loop"]["n"], 2)
        self.assertEqual(result["groups"]["all"]["loop_minus_direct"], 1 / 3)
        self.assertEqual(result["groups"]["all"]["world_bootstrap_95"], [-1, 1])
        self.assertIsNone(result["groups"]["changed"]["world_bootstrap_95"])

    def test_reject_bad_or_incomplete_scores(self):
        row = Question("held-x", "world", "test", "reset", "uk", "base", 0, "Де?", "тут")
        result = {"arm": "direct", "split": "held-x", "row": "0", "result_exact": "1"}
        arms = ("direct",)
        self.assertEqual(load_scores([result], [row], arms), {"direct": {0: 1}})
        for records, message in (
            ([result, result], "duplicate"),
            ([dict(result, split="held-y")], "unexpected"),
            ([dict(result, row="-1")], "unexpected"),
            ([dict(result, result_exact="0.5")], "invalid"),
            ([], "incomplete"),
        ):
            with self.subTest(records=records), self.assertRaisesRegex(ValueError, message):
                load_scores(records, [row], arms)

    def test_native_result_checks_mode_and_cap(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "RESULT.json"
            result = {
                "status": "pass", "rim_rows": [{"row": "0"}],
                "rim_command": ["experiment_rim_host", "--prefix-pack", "pack",
                                "--test", "held", "--tests", "32"],
            }
            path.write_text(json.dumps(result))
            self.assertEqual(run_rows(path, 32), result["rim_rows"])
            with self.assertRaisesRegex(ValueError, "recorded cap"):
                run_rows(path, 4)
            result["rim_command"][1] = "--prefix-state"
            path.write_text(json.dumps(result))
            with self.assertRaisesRegex(ValueError, "prefix-pack"):
                run_rows(path, 32)


if __name__ == "__main__":
    unittest.main()
