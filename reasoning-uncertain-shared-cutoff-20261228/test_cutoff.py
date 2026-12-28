from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build
from score import independent_baseline, read, score

DATA = Path(__file__).parent / "data"


class CutoffTests(unittest.TestCase):
    def test_rebuild(self):
        with TemporaryDirectory() as tmp:
            build(Path(tmp))
            for path in DATA.iterdir():
                self.assertEqual(
                    path.read_bytes(), (Path(tmp) / path.name).read_bytes()
                )

    def test_impossible_mixed_worlds(self):
        keys = read(DATA / "held-key.jsonl.gz")
        for kind in ("impossible_pair", "impossible_sum"):
            rows = [k for k in keys if k["kind"] == kind]
            self.assertEqual(len(rows), 48)
            self.assertTrue(
                all(
                    k["probability"] == [0, 1] and k["independent_probability"][0] > 0
                    for k in rows
                )
            )
        audit = independent_baseline(keys)
        self.assertEqual(audit["rows"]["all"]["false_positive_mass"], 96)
        self.assertEqual(audit["complete_worlds"], 0)

    def test_reduced_fraction_separate_from_numeric_value(self):
        keys = read(DATA / "held-key.jsonl.gz")
        predictions = [
            {"id": k["id"], "answer": "/".join(map(str, k["probability"]))}
            for k in keys
        ]
        expected = score(keys, predictions)
        self.assertEqual(expected["rows"]["all"]["reduced_correct"], 288)
        self.assertEqual(expected["complete_worlds"], 12)
        n, d = keys[0]["probability"]
        predictions[0]["answer"] = f"{n*2}/{d*2}"
        observed = score(keys, predictions)
        self.assertEqual(observed["rows"]["all"]["probability_correct"], 288)
        self.assertEqual(observed["rows"]["all"]["reduced_correct"], 287)


if __name__ == "__main__":
    unittest.main()
