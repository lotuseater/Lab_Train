from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import HERE, build, read
from review import aggregate, prepare


class HandoffTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = read(HERE / "data/input.jsonl")
        cls.keys = read(HERE / "data/key.jsonl")

    def test_frozen_build(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for artifact in out.iterdir():
                self.assertEqual(
                    artifact.read_bytes(), (HERE / "data" / artifact.name).read_bytes()
                )

    def test_matched_bilingual_design(self):
        census = Counter(
            (key["mode"], key["language"], key["arm"]) for key in self.keys
        )
        self.assertEqual(len(self.inputs), 48)
        self.assertEqual(len(census), 12)
        self.assertEqual(set(census.values()), {4})
        for mode, language, arm in census:
            selected = [
                (key, prompt["prompt"].splitlines())
                for key, prompt in zip(self.keys, self.inputs, strict=True)
                if (key["mode"], key["language"], key["arm"]) == (mode, language, arm)
            ]
            self.assertEqual(
                sum(lines[1] == key["criteria"][0] for key, lines in selected), 2
            )

    def test_blinded_raw_output_and_tail_contradiction(self):
        original = [
            {
                "id": key["id"],
                "answer": "\n".join(key["criteria"]) + "\n\n",
                "stop_reason": "eos",
            }
            for key in self.keys
        ]
        changed = [
            {
                **r,
                "answer": r["answer"] + "A contradictory trailing sentence.",
                "stop_reason": "length",
            }
            for r in original[:-1]
        ]
        cards, mapping = prepare(
            self.inputs,
            self.keys,
            {"base": original, "candidate": changed},
            "test salt",
        )
        self.assertEqual(len(cards), 96)
        self.assertTrue(
            all(set(row) == {"id", "prompt", "response", "criteria"} for row in cards)
        )
        self.assertTrue(
            set(r["id"] for r in cards).isdisjoint(r["id"] for r in self.keys)
        )
        self.assertEqual(sum(r["response"].endswith("\n\n") for r in cards), 48)
        self.assertEqual(sum(r["response"].endswith("sentence.") for r in cards), 47)
        grades = [
            {
                "id": row["id"],
                "criteria": [True] * 3,
                "critical_error": row["response"].endswith("sentence."),
            }
            for row in cards
        ]
        result = aggregate(self.keys, mapping, grades)
        self.assertEqual(
            result["base"]["results"]["all"]["worlds"], {"worlds": 12, "complete": 12}
        )
        self.assertEqual(
            result["candidate"]["results"]["all"]["rows"]["all"]["complete"], 0
        )
        self.assertEqual(
            result["candidate"]["results"]["all"]["rows"]["all"]["critical"], 47
        )
        self.assertEqual(result["candidate"]["stop_reasons"], {"length": 47})
        self.assertEqual(result["candidate"]["missing_outputs"], 1)

    def test_identity_validation(self):
        with self.assertRaises(ValueError):
            prepare(
                self.inputs,
                self.keys,
                {"base": [], "candidate": [{"id": "wrong", "answer": ""}]},
                "salt",
            )
        with self.assertRaises(ValueError):
            aggregate(
                self.keys,
                [],
                [{"id": "wrong", "criteria": [True] * 3, "critical_error": False}],
            )


if __name__ == "__main__":
    unittest.main()
