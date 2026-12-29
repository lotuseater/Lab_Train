from collections import Counter, defaultdict
import importlib.util
from pathlib import Path
import re
import tempfile
import unittest

from build import HERE, build, read

DATA = HERE / "data"


def reviewer():
    file = HERE.parent / "ordinary-language-source-handoff-20261229/review.py"
    spec = importlib.util.spec_from_file_location("blind_review", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SearchCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = read(DATA / "key.jsonl")
        cls.inputs = read(DATA / "input.jsonl")

    def test_visible_coverage_and_matched_design(self):
        prompts = {r["id"]: r["prompt"] for r in self.inputs}
        pairs = defaultdict(dict)
        for row in self.keys:
            lines = prompts[row["id"]].splitlines()
            found = "found at place 1" in lines[3] or "знайшли в місці 1" in lines[3]
            (report,) = (s for s in lines[5:7] if s.startswith("A —"))
            scoped = set(map(int, re.findall(r"\d+", report)))
            self.assertEqual(len(scoped), 2)
            if found:
                self.assertNotIn(1, scoped)
            missing = sorted({3, 4} - scoped)
            self.assertEqual(row["unsearched"], missing)
            expected = "present" if found else "unknown" if missing else "absent"
            self.assertEqual(row["result"], expected)
            pairs[row["language"], row["group_id"]][row["arm"]] = (lines, row)
        self.assertEqual(len(pairs), 24)
        types = Counter()
        exhaustive = Counter()
        for pair in pairs.values():
            a, b = (pair[key] for key in ("a", "b"))
            self.assertEqual(a[0][:5] + a[0][7:], b[0][:5] + b[0][7:])
            self.assertEqual(
                Counter(re.findall(r"\w+|[^\w\s]", "\n".join(a[0]))),
                Counter(re.findall(r"\w+|[^\w\s]", "\n".join(b[0]))),
            )
            self.assertNotEqual(a[1]["unsearched"], b[1]["unsearched"])
            types[a[1]["mode"]] += 1
            # Counting four search mentions as exhaustive falsely collapses repeats.
            for _, row in (a, b):
                label = "present" if row["mode"] == "present" else "absent"
                exhaustive[row["mode"]] += label == row["result"]
        self.assertEqual(types, {"single_gap": 8, "double_gap": 8, "present": 8})
        self.assertEqual(exhaustive, {"single_gap": 8, "double_gap": 8, "present": 16})

    def test_byte_identical_rebuild(self):
        with tempfile.TemporaryDirectory() as path:
            build(Path(path))
            for p in DATA.iterdir():
                self.assertEqual(p.read_bytes(), (Path(path) / p.name).read_bytes())

    def test_blind_grading_keeps_late_unsupported_claim(self):
        r = reviewer()
        original = [
            {"id": k["id"], "answer": " ".join(k["criteria"]), "stop_reason": "eos"}
            for k in self.keys
        ]
        changed = [
            (
                {
                    **a,
                    "answer": a["answer"]
                    + "\nAn unsupported claim about an unchecked place.",
                }
                if k["unsearched"]
                else a
            )
            for k, a in zip(self.keys, original, strict=True)
        ]
        cards, mapping = r.prepare(
            self.inputs, self.keys, {"base": original, "changed": changed}, "test salt"
        )
        self.assertEqual(len(cards), 96)
        self.assertTrue(
            all(set(row) == {"id", "prompt", "response", "criteria"} for row in cards)
        )
        adjudicated = [
            {
                "id": c["id"],
                "criteria": [True, True, True],
                "critical_error": "\n" in c["response"],
            }
            for c in cards
        ]
        result = r.aggregate(
            self.keys, mapping, adjudicated, ("status", "coverage", "instruction")
        )
        self.assertEqual(result["base"]["results"]["all"]["worlds"]["complete"], 12)
        self.assertEqual(result["changed"]["results"]["all"]["worlds"]["complete"], 0)
        self.assertEqual(
            result["changed"]["results"]["all"]["rows"]["all"]["critical"], 24
        )


if __name__ == "__main__":
    unittest.main()
