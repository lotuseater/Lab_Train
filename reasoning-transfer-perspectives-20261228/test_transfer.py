import json
from pathlib import Path
import unittest

from build import apply, reverse
from score import read, score
from verify import prefix_legal, verify


DATA = Path(__file__).parent / "data"


class TransferTest(unittest.TestCase):
    def test_final_legal_can_hide_impossible_prefix(self):
        starting = (4, 1, 5, 1)
        events = ((0, 1, 4), (2, 1, 5))
        self.assertEqual(apply(starting, events), ((0, 10, 0, 1), True))
        edited = reverse(events, 0)
        self.assertEqual(apply(starting, edited), ((8, 2, 0, 1), False))
        self.assertFalse(prefix_legal(dict(zip(range(4), starting)), edited))

    def test_every_exported_ledger(self):
        audit = verify(DATA)
        self.assertEqual(audit["unique_shape_count"], 279)
        self.assertEqual(audit["held"]["paired/worlds"]["worlds"], 81)
        self.assertEqual(audit["held-control"]["zero_eligible/worlds"]["worlds"], 18)

    def test_scoring_and_missing_row(self):
        for prefix in ("held", "held-control"):
            keys = list(read(DATA / f"{prefix}-key.jsonl.gz"))
            predictions = [
                {"id": k["id"], "answer": f"{k['actor']}\n{k['delta']:+d}\n{k['total']}"}
                for k in keys
            ]
            correct = score(keys, predictions)
            self.assertEqual(sum(r["joint"] for g, r in correct["rows"].items() if g.endswith("/all")),
                             len(keys))
            self.assertTrue(all(r["worlds"] == r["complete"] for r in correct["worlds"].values()))
            missing = score(keys, predictions[1:])
            self.assertEqual(sum(r["missing"] for g, r in missing["rows"].items() if g.endswith("/all")), 1)
            self.assertEqual(sum(r["worlds"] - r["complete"] for r in missing["worlds"].values()), 1)
            with self.assertRaisesRegex(ValueError, "unexpected or duplicate"):
                score(keys, predictions + predictions[:1])
            json.dumps(missing)


if __name__ == "__main__":
    unittest.main()
