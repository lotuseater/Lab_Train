from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit import compare, index, receipt, surface


def sample(phrases, question="Question?", ident=0):
    prefix = ""
    ends = []
    for phrase in phrases:
        prefix += phrase
        ends.append(len(prefix.encode()))
    raw = prefix + question
    return {
        "index": ident,
        "prompt": raw,
        "statement_ends": ends,
        "question_end": len(raw.encode()),
        "statements": [["rule", {"atom": i}] for i in range(len(ends))],
        "formal": "fixture",
        "subject": "logic",
        "answer": "true",
        "question": ["q", {}],
        "split": "words",
        "seed": 0,
    }


class PairAuditTests(unittest.TestCase):
    def test_local_text_after_divergence_is_not_same_prefix(self):
        a = sample(["Слово. ", "Так. ", "Колір."])
        b = sample(["Слово. ", "Ні. ", "Колір."])
        aa = {
            ("words", 0, 0): {
                "problem_correct": False,
                "statement_correct": [True, False, True],
            }
        }
        bb = {
            ("words", 0, 0): {
                "problem_correct": True,
                "statement_correct": [True, True, False],
            }
        }
        result = compare(
            ("a", {("words", 0, 0): a}), ("b", {("words", 0, 0): b}), aa, bb
        )
        self.assertEqual(result["structure"]["exact_prompts"], 0)
        self.assertEqual(result["structure"]["exact_statement_surface"], 2)
        self.assertEqual(result["structure"]["exact_statement_prefix"], 1)
        self.assertEqual(result["statement_outcomes"]["local_only"]["left_only"], 1)
        self.assertEqual(
            result["statement_outcomes"]["different_surface"]["right_only"], 1
        )
        self.assertEqual(
            result["problem_outcomes"]["different_prompt"]["right_only"], 1
        )

    def test_nonsemantic_match_and_invalid_boundary_rejected(self):
        a = sample(["Слово. "])
        b = deepcopy(a)
        b["answer"] = "false"
        with self.assertRaisesRegex(ValueError, "semantic identity"):
            compare(("a", {("words", 0, 0): a}), ("b", {("words", 0, 0): b}))
        a["statement_ends"] = [1]
        with self.assertRaises(UnicodeDecodeError):
            surface(a)

    def test_same_numeric_index_in_three_splits(self):
        rows = [dict(sample(["a"]), split=split) for split in ("dev", "words", "long")]
        keyed = index(rows)
        self.assertEqual(
            compare(("a", keyed), ("a", keyed))["structure"]["exact_prompts"], 3
        )
        with self.assertRaisesRegex(ValueError, "duplicate split/seed/index"):
            index([*rows, rows[0]])

    def test_receipt_pins_and_no_missing_flags(self):
        row = sample(["a"], ident=3)
        payload = {
            "bank_sha256": "a",
            "rows": [
                {
                    "index": 3,
                    "split": "words",
                    "seed": 0,
                    "statement_correct": [True],
                    "problem_correct": True,
                }
            ],
        }
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "receipt.json"
            p.write_text(json.dumps(payload))
            self.assertEqual(
                set(receipt(p, "a", {("words", 0, 3): row})), {("words", 0, 3)}
            )
            with self.assertRaisesRegex(ValueError, "different wording bank"):
                receipt(p, "b", {("words", 0, 3): row})
            payload["rows"][0]["statement_correct"] = [1]
            p.write_text(json.dumps(payload))
            with self.assertRaisesRegex(ValueError, "invalid correctness"):
                receipt(p, "a", {("words", 0, 3): row})


if __name__ == "__main__":
    unittest.main()
