from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build
from score import read, score

DATA = Path(__file__).parent / "data"


class RetentionTest(unittest.TestCase):
    def test_build_and_single_visible_change(self):
        with TemporaryDirectory() as scratch:
            output = Path(scratch)
            build(output)
            for path in DATA.iterdir():
                self.assertEqual(path.read_bytes(), (output / path.name).read_bytes())
        keys = {row["id"]: row for row in read(DATA / "key.jsonl")}
        pairs = defaultdict(list)
        for row in read(DATA / "input.jsonl"):
            key = keys[row["id"]]
            pairs[key["group_id"], key["language"]].append(row["prompt"].splitlines())
        self.assertEqual(len(pairs), 36)
        for a, b in pairs.values():
            self.assertEqual(
                [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y], [2]
            )

    def test_stale_exception_and_missing(self):
        keys = read(DATA / "key.jsonl")
        gold = [
            {"id": key["id"], "criteria": [True] * 3, "critical_error": False}
            for key in keys
        ]
        stale = [
            (
                dict(grade, criteria=[True, False, True], critical_error=True)
                if key["arm"] == "b"
                else grade
            )
            for key, grade in zip(keys, gold, strict=True)
        ]
        report = score(keys, stale, gold)
        self.assertEqual(report["worlds"]["lost"], 18)
        self.assertEqual(report["paired_changes"]["all"]["exception_lost"], 36)
        self.assertEqual(report["rows"]["all"]["complete"], 36)
        self.assertEqual(report["rows"]["all"]["critical"], 36)
        self.assertEqual(report["pairs"]["uk"]["both_complete"], 0)
        self.assertEqual(score(keys, gold[1:], gold)["rows"]["all"]["missing"], 1)

    def test_critical_flag_blocks_full_pass(self):
        keys = read(DATA / "key.jsonl")
        first = {"id": keys[0]["id"], "criteria": [True] * 3, "critical_error": True}
        valid = score(keys, [first])
        self.assertEqual(valid["rows"]["all"]["complete"], 0)
        with self.assertRaisesRegex(ValueError, "invalid adjudication"):
            score(keys, [dict(first, critical_error=1)])


if __name__ == "__main__":
    unittest.main()
