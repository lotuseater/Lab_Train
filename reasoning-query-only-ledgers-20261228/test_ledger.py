from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, interval_verdict
from score import read, score

DATA = Path(__file__).parent / "data"


class LedgerTest(unittest.TestCase):
    def test_inclusive_boundary(self):
        self.assertEqual(interval_verdict(3, 4, 1, 5, 8), "true")
        self.assertEqual(interval_verdict(3, 4, 1, 5, 12), "unknown")
        self.assertEqual(interval_verdict(3, 4, 1, 5, 13), "false")

    def test_reproducible_oracles(self):
        with TemporaryDirectory() as scratch:
            build(Path(scratch))
            for original in DATA.iterdir():
                self.assertEqual(
                    original.read_bytes(), (Path(scratch) / original.name).read_bytes()
                )

    def test_exact_and_query_blind(self):
        keys = read(DATA / "dev-key.jsonl.gz")
        exact = [{"id": row["id"], "answer": row["label"]} for row in keys]
        self.assertEqual(score(keys, exact)["complete_worlds"], 72)
        self.assertEqual(score(keys, exact[1:])["complete_worlds"], 71)
        blind = [
            {
                "id": row["id"],
                "answer": "unknown" if row["language"] == "en" else "невідомо",
            }
            for row in keys
        ]
        result = score(keys, blind)
        self.assertEqual(result["rows"]["all"]["correct"], 288)
        self.assertEqual(result["triplets"]["correct"], 0)
        self.assertTrue(
            all(pair["both_correct"] == 0 for pair in result["query_pairs"].values())
        )


if __name__ == "__main__":
    unittest.main()
