from collections import Counter, defaultdict
import importlib.util
from pathlib import Path
import tempfile
import unittest

from build import HERE, build, read


def review_module():
    # Reuse the production card and grading workflow from the earlier prose suite.
    path = HERE.parent / "ordinary-language-source-handoff-20261229/review.py"
    spec = importlib.util.spec_from_file_location("handoff_review", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AssignmentHandoffTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = read(HERE / "data/input.jsonl")
        cls.keys = read(HERE / "data/key.jsonl")

    def test_fixed_cases_and_recipient_mapping(self):
        prompts = {row["id"]: row["prompt"] for row in self.inputs}
        counts = Counter()
        pairs = defaultdict(dict)
        first_task_matches = 0
        for row in self.keys:
            lines = prompts[row["id"]].splitlines()
            mapping = dict(line.split(" — ", 1) for line in lines[2:4])
            tasks = dict(line.split(" — ", 1) for line in lines[5:7])
            query = lines[-1]
            candidates = [name for name in mapping if name + "." in query]
            self.assertEqual(len(candidates), 1)
            expected = tasks[mapping[candidates[0]]]
            self.assertEqual(expected, " ".join(row["criteria"][:2]))
            first_task_matches += expected == next(iter(tasks.values()))
            self.assertEqual(lines[8], row["criteria"][2])
            counts[row["mode"], row["language"], row["arm"]] += 1
            pairs[row["language"], row["group_id"]][row["arm"]] = lines
        self.assertEqual(len(counts), 12)
        self.assertEqual(set(counts.values()), {4})
        self.assertEqual(len(pairs), 24)
        self.assertEqual(first_task_matches, 24)
        for pair in pairs.values():
            self.assertEqual(
                pair["a"][:2] + pair["a"][4:], pair["b"][:2] + pair["b"][4:]
            )

    def test_frozen_build(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for file in (HERE / "data").iterdir():
                self.assertEqual(file.read_bytes(), (out / file.name).read_bytes())

    def test_blinded_full_response_and_named_criteria(self):
        review = review_module()
        originals = [
            {"id": row["id"], "answer": " ".join(row["criteria"]), "stop_reason": "eos"}
            for row in self.keys
        ]
        by_world = {(k["group_id"], k["language"], k["arm"]): k for k in self.keys}
        tails = []
        for key, original in zip(self.keys, originals, strict=True):
            counterpart = by_world[
                key["group_id"], key["language"], "b" if key["arm"] == "a" else "a"
            ]
            tails.append(
                {
                    **original,
                    "answer": original["answer"] + "\n" + counterpart["criteria"][0],
                }
            )
        cards, mapping = review.prepare(
            self.inputs, self.keys, {"base": originals, "changed": tails}, "test-salt"
        )
        self.assertEqual(len(cards), 96)
        self.assertTrue(
            all(set(row) == {"id", "prompt", "response", "criteria"} for row in cards)
        )
        grades = [
            {
                "id": row["id"],
                "criteria": [True] * 3,
                "critical_error": "\n" in row["response"],
            }
            for row in cards
        ]
        result = review.aggregate(
            self.keys, mapping, grades, ("action", "scope", "shared_instruction")
        )
        self.assertEqual(result["base"]["results"]["all"]["worlds"]["complete"], 12)
        self.assertEqual(result["changed"]["results"]["all"]["worlds"]["complete"], 0)
        self.assertEqual(
            result["changed"]["results"]["all"]["rows"]["all"]["critical"], 48
        )
        self.assertEqual(result["base"]["results"]["all"]["rows"]["all"]["scope"], 48)
        with self.assertRaisesRegex(ValueError, "nonreserved"):
            review.aggregate(self.keys, mapping, grades, ("action", "rows", "scope"))


if __name__ == "__main__":
    unittest.main()
